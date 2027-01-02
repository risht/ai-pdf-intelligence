"""Judge the saved AI answers with DeepEval.

1. Main environment:      python run_evaluation.py
2. DeepEval environment:  .venv-eval\\Scripts\\python run_deepeval.py
"""
import json
import os
import re
import sys
from pathlib import Path

os.environ["DEEPEVAL_TELEMETRY_OPT_OUT"] = "YES"  # send nothing to DeepEval

try:
    from deepeval.metrics import (  # type: ignore
        AnswerRelevancyMetric,
        FaithfulnessMetric,
    )
    from deepeval.models import DeepEvalBaseLLM  # type: ignore
    from deepeval.test_case import LLMTestCase  # type: ignore
except ImportError as error:
    raise ImportError(
        "DeepEval is not available. Run: .venv-eval\\Scripts\\python run_deepeval.py"
    ) from error

from app.rag.llm_client import OllamaClient

ANSWERS = Path("reports/ai_evaluation.json")
REPORT = Path("reports/deepeval.json")
THRESHOLD = 0.7

# Wrong on purpose: a good judge must give these a low score
BAD_ANSWERS = [
    {
        "question": "What is the maximum bet?",
        "answer": "The maximum bet is 900 coins.",
        "metric": "faithfulness",
    },
    {
        "question": "What is the maximum bet?",
        "answer": "Three bonus symbols start the bonus round.",
        "metric": "relevancy",
    },
]


class OllamaJudge(DeepEvalBaseLLM):
    """Lets DeepEval use the local model as its judge."""

    def __init__(self, client):
        self.client = client
        super().__init__(client.model)

    def load_model(self):
        return self.client

    def get_model_name(self):
        return self.client.model

    def generate(self, prompt, schema=None):
        if schema is None:
            return self.client.generate(prompt)

        text = self.client.generate(prompt, schema.model_json_schema())
        try:
            return schema.model_validate_json(text)
        except ValueError:
            return text  # DeepEval tries to read the JSON itself

    async def a_generate(self, prompt, schema=None):
        return self.generate(prompt, schema)


def judge(metric_name, model, question, answer, context):
    """Return the score from 0 to 1 and the judge's reason."""
    metrics = {"faithfulness": FaithfulnessMetric, "relevancy": AnswerRelevancyMetric}
    metric = metrics[metric_name](threshold=THRESHOLD, model=model, async_mode=False)
    test_case = LLMTestCase(
        input=question,
        # Source numbers such as [1] would only confuse the judge
        actual_output=re.sub(r"\s*\[\d+\]", "", answer),
        retrieval_context=context,
    )
    metric.measure(test_case, _show_indicator=False)
    return round(metric.score, 2), metric.reason


def main() -> int:
    if not ANSWERS.exists():
        print("Run python run_evaluation.py first")
        return 2

    saved = json.loads(ANSWERS.read_text(encoding="utf-8"))["results"]
    # Refusals make no claims, so judge every third real answer
    answers = [item for item in saved if item["pages"]][::3]
    if not answers or not answers[0].get("context"):
        print("The saved answers have no context. Run python run_evaluation.py again")
        return 2

    model = OllamaJudge(OllamaClient())
    context = answers[0]["context"]
    results = []

    print("Checking the judge with two wrong answers...")
    for item in BAD_ANSWERS:
        score, reason = judge(
            item["metric"], model, item["question"], item["answer"], context
        )
        caught = score < THRESHOLD
        results.append({**item, "type": "judge_check", "score": score,
                        "passed": caught, "reason": reason})
        print(f"  {'CAUGHT' if caught else 'MISSED'} {item['metric']} "
              f"{score}: {item['answer']}")

    print("\nJudging the real answers...")
    for item in answers:
        for name in ("faithfulness", "relevancy"):
            score, reason = judge(
                name, model, item["question"], item["answer"], item["context"]
            )
            passed = score >= THRESHOLD
            results.append({"question": item["question"], "answer": item["answer"],
                            "metric": name, "type": "answer", "score": score,
                            "passed": passed, "reason": reason})
            print(f"  {'PASS' if passed else 'FAIL'} {name} {score}: "
                  f"{item['question']}")
            if not passed:
                print(f"      Answer: {item['answer']}\n      Reason: {reason}")

    for name in ("faithfulness", "relevancy"):
        scores = [r["score"] for r in results
                  if r["type"] == "answer" and r["metric"] == name]
        print(f"\nAverage {name}: {sum(scores) / len(scores):.2f}", end="")

    REPORT.write_text(
        json.dumps({"judge": model.get_model_name(), "results": results},
                   indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    print(f"\nReport: {REPORT}")
    return 0 if all(result["passed"] for result in results) else 1


if __name__ == "__main__":
    sys.exit(main())
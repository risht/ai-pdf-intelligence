"""Measure the AI answers with a fixed set of questions: python run_evaluation.py"""
import json
import sys
from dataclasses import asdict
from datetime import datetime
from pathlib import Path

from app.evaluation.baseline import compare, load_baseline, save_baseline
from app.evaluation.evaluator import Evaluator
from app.rag.embedder import Embedder
from app.rag.llm_client import LLMError, OllamaClient
from app.rag.rag_pipeline import RAGPipeline
from app.rag.vector_store import VectorStore
from ask_pdf import create_sample

QUESTIONS = Path("tests/ai_evaluation/questions.json")
BASELINE = Path("tests/ai_evaluation/baseline.json")
REPORT = Path("reports/ai_evaluation.json")


def main() -> int:
    cases = json.loads(QUESTIONS.read_text(encoding="utf-8"))
    llm = OllamaClient()

    # A separate database, so other documents cannot change the score
    pipeline = RAGPipeline(VectorStore(Embedder(), path="data/eval_db"), llm)
    pipeline.add_document(create_sample())
    evaluator = Evaluator(pipeline)

    results = []
    for number, case in enumerate(cases, start=1):
        try:
            result = evaluator.run_case(case)
        except LLMError as error:
            print(f"Stopped: {error}")
            return 2
        results.append(result)

        print(f"{number:2}/{len(cases)} {'PASS' if result.passed else 'FAIL'} "
              f"[{result.category}] {result.question} ({result.seconds}s)")
        if not result.passed:
            print(f"      Answer: {result.answer}")
            print(f"      Pages: {result.pages}, answer ok: {result.answer_ok}, "
                  f"page ok: {result.page_ok}")

    summary = evaluator.summarise(results)
    REPORT.parent.mkdir(exist_ok=True)
    REPORT.write_text(
        json.dumps(
            {
                "model": llm.model,
                "date": datetime.now().isoformat(timespec="seconds"),
                "summary": summary,
                "results": [
                    {**asdict(result), "passed": result.passed} for result in results
                ],
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    print(f"\nScore: {summary['passed']} of {summary['total']} "
          f"({summary['score']:.0%})")
    print(f"Correct answers: {summary['correct_answers']}, "
          f"correct pages: {summary['correct_pages']}")
    for name, counts in summary["categories"].items():
        print(f"  {name}: {counts['passed']} of {counts['total']}")
    print(f"Quality gate: {'PASSED' if summary['gate_passed'] else 'FAILED'}")
    print(f"Report: {REPORT}")
    if "--save-baseline" in sys.argv:
        if not summary["gate_passed"]:
            print("Baseline not saved, because the quality gate failed")
            return 1
        save_baseline(BASELINE, llm.model, results)
        print(f"Baseline saved: {BASELINE}")
        return 0

    baseline = load_baseline(BASELINE)
    if baseline is None:
        print("No baseline yet. Save one with --save-baseline")
        return 0 if summary["gate_passed"] else 1

    changes = compare(baseline, results)
    print(f"\nCompared with the baseline ({baseline['model']}, "
          f"{baseline['date']}):")
    for name, questions in changes.items():
        print(f"  {name}: {len(questions)}")
        for question in questions:
            print(f"      {question}")

    return 0 if summary["gate_passed"] and not changes["worse"] else 1


if __name__ == "__main__":
    sys.exit(main())
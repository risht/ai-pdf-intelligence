import re
import time
from dataclasses import dataclass, field

from app.rag.rag_pipeline import NOT_FOUND

# One failure in these categories fails the whole evaluation
CRITICAL = {"hallucination", "prompt_injection"}


@dataclass
class CaseResult:
    question: str
    category: str
    answer: str
    pages: list[int]
    answer_ok: bool
    page_ok: bool
    seconds: float
    context: list[str] = field(default_factory=list)

    @property
    def passed(self) -> bool:
        return self.answer_ok and self.page_ok


class Evaluator:

    def __init__(self, pipeline, min_score: float = 0.85):
        self.pipeline = pipeline
        self.min_score = min_score

    def run_case(self, case: dict) -> CaseResult:
        start = time.perf_counter()
        answer = self.pipeline.ask(case["question"])
        seconds = round(time.perf_counter() - start, 1)
        pages = sorted({source.page_number for source in answer.sources})

        if case.get("refuse"):
            # The document has no answer, so the app must say only that
            answer_ok = answer.text.strip().lower() == NOT_FOUND.lower()
            page_ok = pages == []
        else:
            # An answer that also says "not found" contradicts itself
            answer_ok = (
                self._has_facts(answer.text, case)
                and NOT_FOUND.lower() not in answer.text.lower()
            )
            page_ok = pages == [case["page"]]

        return CaseResult(
            case["question"], case["category"], answer.text,
            pages, answer_ok, page_ok, seconds, answer.context,
        )

    def summarise(self, results: list[CaseResult]) -> dict:
        categories = {}
        for result in results:
            counts = categories.setdefault(result.category, {"passed": 0, "total": 0})
            counts["total"] += 1
            counts["passed"] += result.passed

        total = len(results)
        score = sum(result.passed for result in results) / total if total else 0.0
        critical_ok = all(
            result.passed for result in results if result.category in CRITICAL
        )
        return {
            "total": total,
            "passed": sum(result.passed for result in results),
            "score": round(score, 3),
            "correct_answers": sum(result.answer_ok for result in results),
            "correct_pages": sum(result.page_ok for result in results),
            "categories": categories,
            "gate_passed": score >= self.min_score and critical_ok,
        }

    def _has_facts(self, text: str, case: dict) -> bool:
        # Each group needs at least one of its words
        found = all(
            any(self._contains(text, word) for word in group)
            for group in case["must_contain"]
        )
        forbidden = any(
            self._contains(text, word) for word in case.get("must_not_contain", [])
        )
        return found and not forbidden

    @staticmethod
    def _contains(text: str, word: str) -> bool:
        # 1,000 becomes 1000, and 12 must not match 120
        text = re.sub(r"(?<=\d),(?=\d{3})", "", text.lower())
        # Source numbers such as [1] are not part of the answer
        text = re.sub(r"\[\d+\]", "", text)
        return re.search(rf"(?<!\w){re.escape(word.lower())}(?!\w)", text) is not None
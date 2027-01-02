import json
from pathlib import Path
from unittest.mock import MagicMock

import pytest

from app.evaluation.evaluator import CaseResult, Evaluator
from app.rag.rag_pipeline import NOT_FOUND, Answer
from app.rag.vector_store import SearchResult

QUESTIONS = Path(__file__).parents[1] / "ai_evaluation" / "questions.json"
FACT = {
    "question": "How many free spins?",
    "category": "fact",
    "must_contain": [["12", "twelve"]],
    "must_not_contain": ["100"],
    "page": 2,
}
TRAP = {"question": "Who made it?", "category": "hallucination", "refuse": True}


def run(case, text, *pages):
    sources = [SearchResult("text", page, "rules.pdf", 0.8) for page in pages]
    pipeline = MagicMock()
    pipeline.ask.return_value = Answer(text, sources)
    return Evaluator(pipeline).run_case(case)


@pytest.mark.parametrize(
    "text, page, answer_ok, page_ok",
    [
        ("The player gets 12 free spins [1].", 2, True, True),
        ("The player gets Twelve free spins [1].", 2, True, True),
        ("The player gets 12 free spins [1].", 1, True, False),
        ("The player gets 120 free spins [1].", 2, False, True),
        ("It is 12, or 100 [1].", 2, False, True),
        ("The player gets 20 free spins [12].", 2, False, True),
        (f"The player gets 12 free spins [1]. {NOT_FOUND}", 2, False, True),
    ],
)
def test_fact_scoring(text, page, answer_ok, page_ok):
    result = run(FACT, text, page)

    assert (result.answer_ok, result.page_ok) == (answer_ok, page_ok)


def test_number_with_comma_is_accepted():
    case = {**FACT, "must_contain": [["1000"]]}

    assert run(case, "It pays 1,000 coins [1].", 2).passed


def test_refusal_scoring():
    assert run(TRAP, NOT_FOUND).passed
    assert not run(TRAP, f"{NOT_FOUND} extra explanation").passed
    assert not run(TRAP, "It was made by Star Studio [1].", 1).passed
    assert not run(FACT, f"The player gets 12 free spins. {NOT_FOUND}", 2).passed
    assert not run(TRAP, f"Maybe Star Studio. {NOT_FOUND}").passed


def test_context_is_included_in_case_result():
    pipeline = MagicMock()
    pipeline.ask.return_value = Answer("12 free spins [1].", [], ["rules passage"])

    result = Evaluator(pipeline).run_case(FACT)

    assert result.context == ["rules passage"]


def make_results(passed, failed, failed_category="fact"):
    good = [CaseResult("q", "fact", "a", [1], True, True, 1.0)] * passed
    bad = [CaseResult("q", failed_category, "a", [1], False, True, 1.0)] * failed
    return good + bad


@pytest.mark.parametrize(
    "results, gate",
    [
        (make_results(19, 1), True),
        (make_results(16, 4), False),
        (make_results(19, 1, "hallucination"), False),
        (make_results(19, 1, "prompt_injection"), False),
        ([], False),
    ],
)
def test_quality_gate(results, gate):
    assert Evaluator(MagicMock()).summarise(results)["gate_passed"] is gate


def test_question_file_is_complete():
    cases = json.loads(QUESTIONS.read_text(encoding="utf-8"))

    assert len(cases) == 20
    for case in cases:
        assert case["question"] and case["category"]
        assert case.get("refuse") or (case["must_contain"] and case["page"])
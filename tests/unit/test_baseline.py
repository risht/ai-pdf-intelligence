from app.evaluation.baseline import compare, load_baseline, save_baseline
from app.evaluation.evaluator import CaseResult


def result(question, passed):
    return CaseResult(question, "fact", "answer", [1], passed, True, 1.0)


def test_saved_baseline_can_be_loaded(tmp_path):
    path = tmp_path / "baseline.json"

    save_baseline(path, "test-model", [result("A", True), result("B", False)])

    baseline = load_baseline(path)
    assert baseline["model"] == "test-model"
    assert baseline["passed"] == {"A": True, "B": False}


def test_missing_baseline_returns_none(tmp_path):
    assert load_baseline(tmp_path / "missing.json") is None


def test_changes_are_found_even_if_the_score_is_the_same():
    baseline = {"passed": {"A": True, "B": False, "C": True, "D": False}}
    results = [
        result("A", False),
        result("B", True),
        result("C", True),
        result("D", False),
        result("E", True),
    ]

    assert compare(baseline, results) == {
        "worse": ["A"],
        "better": ["B"],
        "new": ["E"],
    }

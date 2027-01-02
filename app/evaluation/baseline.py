import json
from datetime import date
from pathlib import Path


def save_baseline(path: Path, model: str, results: list) -> None:
    """Save which questions passed, to compare later runs with."""
    baseline = {
        "model": model,
        "date": date.today().isoformat(),
        "passed": {result.question: result.passed for result in results},
    }
    path.write_text(
        json.dumps(baseline, indent=2, ensure_ascii=False), encoding="utf-8"
    )


def load_baseline(path: Path) -> dict | None:
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def compare(baseline: dict, results: list) -> dict[str, list[str]]:
    """List the questions that became worse or better, and the new ones."""
    before = baseline["passed"]
    return {
        "worse": [
            result.question for result in results
            if before.get(result.question) and not result.passed
        ],
        "better": [
            result.question for result in results
            if before.get(result.question) is False and result.passed
        ],
        "new": [
            result.question for result in results if result.question not in before
        ],
    }

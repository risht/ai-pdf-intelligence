from dataclasses import asdict, dataclass
from typing import Any

from app.extraction.document_extractor import ExtractionResult


@dataclass
class Discrepancy:
    field: str
    expected: Any
    actual: Any
    problem: str  # "missing", "unexpected" or "different"


class DocumentComparator:

    def compare(
        self, expected: ExtractionResult, actual: ExtractionResult
    ) -> list[Discrepancy]:
        # Turn both documents into {field name: value}, then compare them
        expected_values = self._flatten(expected)
        actual_values = self._flatten(actual)

        discrepancies = []

        for name in expected_values | actual_values:
            first = expected_values.get(name)
            second = actual_values.get(name)

            if self._normalise(first) == self._normalise(second):
                continue

            if second is None:
                problem = "missing"
            elif first is None:
                problem = "unexpected"
            else:
                problem = "different"

            discrepancies.append(Discrepancy(name, first, second, problem))

        return discrepancies

    @staticmethod
    def _flatten(result: ExtractionResult) -> dict:
        values = asdict(result.invoice)

        for number, item in enumerate(result.line_items, start=1):
            for name, value in asdict(item).items():
                values[f"line_items[{number}].{name}"] = value

        return values

    @staticmethod
    def _normalise(value):
        # Ignore differences in capital letters, spaces and tiny decimals
        if isinstance(value, str):
            return " ".join(value.split()).lower()
        if isinstance(value, float):
            return round(value, 2)
        return value
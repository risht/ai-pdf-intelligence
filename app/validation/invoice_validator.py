from dataclasses import asdict, dataclass, field
from datetime import datetime

from app.extraction.document_extractor import ExtractionResult

TOLERANCE = 0.01


@dataclass
class Issue:
    field: str
    problem: str  # "missing", "incorrect" or "warning"
    message: str


@dataclass
class ValidationReport:
    issues: list[Issue] = field(default_factory=list)

    @property
    def is_valid(self) -> bool:
        # Warnings need a human check but do not fail the invoice
        return all(issue.problem == "warning" for issue in self.issues)

    def to_dict(self) -> dict:
        return {"is_valid": self.is_valid, **asdict(self)}


class InvoiceValidator:

    REQUIRED_FIELDS = ["invoice_number", "date", "vendor", "total"]

    def validate(self, result: ExtractionResult) -> ValidationReport:
        issues = (
            self._check_required(result.invoice)
            + self._check_date(result.invoice.date)
            + self._check_total(result.invoice.total)
            + self._check_line_items(result)
        )
        return ValidationReport(issues)

    def _check_required(self, invoice) -> list[Issue]:
        return [
            Issue(name, "missing", f"{name} was not found")
            for name in self.REQUIRED_FIELDS
            if getattr(invoice, name) is None
        ]

    def _check_date(self, date) -> list[Issue]:
        if date is None:
            return []
        try:
            datetime.strptime(date.replace("/", "-"), "%d-%m-%Y")
            return []
        except ValueError:
            return [Issue("date", "incorrect", f"{date} is not a real date")]

    def _check_total(self, total) -> list[Issue]:
        if total is None or total > 0:
            return []
        return [Issue("total", "incorrect", "Total must be more than zero")]

    def _check_line_items(self, result) -> list[Issue]:
        issues = []

        for number, item in enumerate(result.line_items, start=1):
            expected = item.quantity * item.unit_price
            if not self._same_amount(expected, item.amount):
                issues.append(Issue(
                    f"line_items[{number}].amount",
                    "incorrect",
                    f"Expected {expected:.2f}, found {item.amount:.2f}",
                ))

        total = result.invoice.total
        if result.line_items and total is not None:
            items_total = sum(item.amount for item in result.line_items)
            if not self._same_amount(items_total, total):
                # Tax, discount or shipping can explain this difference
                issues.append(Issue(
                    "total",
                    "warning",
                    f"Line items add up to {items_total:.2f}, "
                    f"but total is {total:.2f}",
                ))

        return issues

    @staticmethod
    def _same_amount(first: float, second: float) -> bool:
        return round(abs(first - second), 2) <= TOLERANCE
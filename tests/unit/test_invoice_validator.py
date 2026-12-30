import pytest

from app.extraction.document_extractor import ExtractionResult
from app.extraction.invoice_extractor import Invoice
from app.extraction.table_extractor import LineItem
from app.validation.invoice_validator import InvoiceValidator


def make_result(items=None, **changes):
    """A correct invoice, with only the given values changed."""
    values = {
        "invoice_number": "INV-10045",
        "date": "30-12-2026",
        "vendor": "ABC Traders",
        "total": 8450.0,
    }
    values.update(changes)

    if items is None:
        items = [
            LineItem("Keyboard", 2, 1500.0, 3000.0),
            LineItem("Monitor", 1, 5450.0, 5450.0),
        ]
    return ExtractionResult(invoice=Invoice(**values), line_items=items)


def problems(report):
    return [(issue.field, issue.problem) for issue in report.issues]


def test_correct_invoice_is_valid():
    report = InvoiceValidator().validate(make_result())

    assert report.to_dict() == {"is_valid": True, "issues": []}


@pytest.mark.parametrize("name", ["invoice_number", "date", "vendor", "total"])
def test_missing_field_is_reported(name):
    report = InvoiceValidator().validate(make_result(**{name: None}))

    assert report.is_valid is False
    assert problems(report) == [(name, "missing")]


@pytest.mark.parametrize("date", ["45-13-2026", "29-02-2026"])
def test_impossible_date_is_incorrect(date):
    report = InvoiceValidator().validate(make_result(date=date))

    assert report.is_valid is False
    assert problems(report) == [("date", "incorrect")]


def test_zero_total_is_incorrect():
    report = InvoiceValidator().validate(make_result(items=[], total=0.0))

    assert problems(report) == [("total", "incorrect")]


def test_wrong_line_amount_is_incorrect():
    items = [LineItem("Keyboard", 2, 1500.0, 8450.0)]

    report = InvoiceValidator().validate(make_result(items=items))

    assert report.is_valid is False
    assert problems(report) == [("line_items[1].amount", "incorrect")]


def test_total_different_from_items_is_a_warning():
    report = InvoiceValidator().validate(make_result(total=9971.0))

    assert report.is_valid is True
    assert problems(report) == [("total", "warning")]


def test_small_rounding_difference_is_allowed():
    items = [LineItem("Cable", 3, 33.333, 100.0)]

    report = InvoiceValidator().validate(make_result(items=items, total=100.0))

    assert report.issues == []
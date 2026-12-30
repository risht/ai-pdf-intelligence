import pytest

from app.extraction.document_extractor import ExtractionResult
from app.extraction.invoice_extractor import Invoice
from app.extraction.table_extractor import LineItem
from app.validation.document_comparator import Discrepancy, DocumentComparator


def make_result(items=None, **changes):
    values = {
        "invoice_number": "INV-10045",
        "date": "30-12-2026",
        "vendor": "ABC Traders",
        "total": 3000.0,
    }
    values.update(changes)

    if items is None:
        items = [LineItem("Keyboard", 2.0, 1500.0, 3000.0)]
    return ExtractionResult(invoice=Invoice(**values), line_items=items)


def test_same_documents_have_no_discrepancies():
    assert DocumentComparator().compare(make_result(), make_result()) == []


@pytest.mark.parametrize(
    "expected, actual, problem",
    [
        (3000.0, 8000.0, "different"),
        (3000.0, None, "missing"),
        (None, 3000.0, "unexpected"),
    ],
)
def test_total_discrepancies(expected, actual, problem):
    result = DocumentComparator().compare(
        make_result(total=expected), make_result(total=actual)
    )

    assert result == [Discrepancy("total", expected, actual, problem)]


def test_capital_letters_and_spaces_are_ignored():
    result = DocumentComparator().compare(
        make_result(vendor="ABC Traders"), make_result(vendor="abc  traders")
    )

    assert result == []


def test_changed_quantity_is_found():
    changed = [LineItem("Keyboard", 5.0, 1500.0, 3000.0)]

    result = DocumentComparator().compare(make_result(), make_result(items=changed))

    assert result == [
        Discrepancy("line_items[1].quantity", 2.0, 5.0, "different")
    ]


def test_missing_line_item_is_found():
    result = DocumentComparator().compare(make_result(), make_result(items=[]))

    assert len(result) == 4
    assert {item.problem for item in result} == {"missing"}
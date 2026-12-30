import pytest

from app.extraction.invoice_extractor import Invoice, InvoiceExtractor

SAMPLE = """INVOICE

Invoice Number: INV-10045
Date: 30-12-2026

Vendor: ABC Traders

Total: 8450.00
"""


def test_extracts_all_fields():
    assert InvoiceExtractor().extract(SAMPLE) == Invoice(
        invoice_number="INV-10045",
        date="30-12-2026",
        vendor="ABC Traders",
        total=8450.0,
    )


@pytest.mark.parametrize(
    "text, expected",
    [
        ("Total: 8,450.50", 8450.5),
        ("Grand Total: Rs. 1,200", 1200.0),
        ("Subtotal: 100.00\nTotal: 118.00", 118.0),
        ("Subtotal: 100.00", None),
    ],
)
def test_total_formats(text, expected):
    assert InvoiceExtractor().extract(text).total == expected


def test_due_date_is_not_invoice_date():
    assert InvoiceExtractor().extract("Due Date: 15-01-2027").date is None


def test_missing_fields_are_none():
    assert InvoiceExtractor().extract("") == Invoice()
import json

import pymupdf

from app.extraction.document_extractor import DocumentExtractor
from app.validation.document_comparator import DocumentComparator
from app.validation.invoice_validator import InvoiceValidator
from app.validation.report_writer import ReportWriter


def make_invoice_pdf(path, total):
    lines = [
        "Invoice Number: INV-10045",
        "Date: 30-12-2026",
        "Vendor: ABC Traders",
        f"Total: {total}",
    ]
    with pymupdf.open() as document:
        page = document.new_page()
        for number, line in enumerate(lines):
            page.insert_text((50, 80 + number * 30), line, fontsize=14)
        document.save(path)
    return str(path)


def test_compares_two_pdfs_and_saves_report(tmp_path):
    extractor = DocumentExtractor()
    first = extractor.extract(make_invoice_pdf(tmp_path / "a.pdf", "8,450.00"))
    second = extractor.extract(make_invoice_pdf(tmp_path / "b.pdf", "3,450.00"))
    output = tmp_path / "reports" / "result.json"

    ReportWriter().write(
        str(output),
        InvoiceValidator().validate(second),
        DocumentComparator().compare(first, second),
    )

    assert json.loads(output.read_text(encoding="utf-8")) == {
        "is_valid": True,
        "issues": [],
        "matches": False,
        "discrepancies": [
            {
                "field": "total",
                "expected": 8450.0,
                "actual": 3450.0,
                "problem": "different",
            }
        ],
    }


def test_report_without_comparison(tmp_path):
    result = DocumentExtractor().extract(
        make_invoice_pdf(tmp_path / "a.pdf", "8,450.00")
    )

    report = ReportWriter().write(
        str(tmp_path / "result.json"), InvoiceValidator().validate(result)
    )

    assert report == {"is_valid": True, "issues": []}
import json
import shutil

import pymupdf
import pytesseract
import pytest

from app.extraction.document_extractor import DocumentExtractor

needs_tesseract = pytest.mark.skipif(
    shutil.which(pytesseract.pytesseract.tesseract_cmd) is None,
    reason="Tesseract is not installed",
)

FIELDS = [
    "Invoice Number: INV-10045",
    "Date: 30-12-2026",
    "Vendor: ABC Traders",
    "Total: 8,450.00",
]
TABLE = [
    ["Description", "Quantity", "Unit Price", "Amount"],
    ["Keyboard", "2", "1,500.00", "3,000.00"],
    ["Monitor", "1", "5,450.00", "5,450.00"],
]
EXPECTED_INVOICE = {
    "invoice_number": "INV-10045",
    "date": "30-12-2026",
    "vendor": "ABC Traders",
    "total": 8450.0,
}


def draw_invoice(page):
    for number, line in enumerate(FIELDS):
        page.insert_text((50, 80 + number * 30), line, fontsize=14)

    for r, row in enumerate(TABLE):
        for c, value in enumerate(row):
            x, y = 50 + c * 120, 250 + r * 30
            page.draw_rect(pymupdf.Rect(x, y, x + 120, y + 30))
            page.insert_text((x + 5, y + 20), value, fontsize=11)


def test_digital_invoice(tmp_path):
    path = tmp_path / "digital.pdf"
    with pymupdf.open() as document:
        draw_invoice(document.new_page())
        document.save(path)

    result = DocumentExtractor().extract(str(path)).to_dict()

    assert result["page_types"] == ["digital"]
    assert result["invoice"] == EXPECTED_INVOICE
    assert [item["amount"] for item in result["line_items"]] == [3000.0, 5450.0]
    assert json.loads(json.dumps(result)) == result


@needs_tesseract
def test_scanned_invoice_fields(tmp_path):
    path = tmp_path / "scanned.pdf"
    with pymupdf.open() as source, pymupdf.open() as document:
        draw_invoice(source.new_page())
        picture = source[0].get_pixmap(dpi=200)
        page = document.new_page()
        page.insert_image(page.rect, pixmap=picture)
        document.save(path)

    result = DocumentExtractor().extract(str(path)).to_dict()

    assert result["page_types"] == ["scanned"]
    assert result["invoice"] == EXPECTED_INVOICE


def test_invalid_file_raises_error(tmp_path):
    with pytest.raises(ValueError, match="PDF file does not exist"):
        DocumentExtractor().extract(str(tmp_path / "missing.pdf"))
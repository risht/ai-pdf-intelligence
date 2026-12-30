from unittest.mock import MagicMock

import pymupdf

from app.ocr.page_processor import PageProcessor


def test_digital_page_does_not_use_ocr():
    ocr = MagicMock()
    with pymupdf.open() as document:
        page = document.new_page()
        page.insert_text((72, 72), "Invoice 1001")

        result = PageProcessor(ocr_engine=ocr).process(page)

    assert result == {"page_type": "digital", "text": "Invoice 1001"}
    ocr.extract_text.assert_not_called()


def test_scanned_page_uses_ocr():
    ocr = MagicMock()
    ocr.extract_text.return_value = "Scanned text"
    with pymupdf.open() as document:
        page = document.new_page()
        image = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, 100, 100))
        image.clear_with(200)
        page.insert_image(page.rect, pixmap=image, keep_proportion=False)

        result = PageProcessor(ocr_engine=ocr).process(page)

    assert result == {"page_type": "scanned", "text": "Scanned text"}
    ocr.extract_text.assert_called_once()
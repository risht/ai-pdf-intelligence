import shutil

import numpy as np
import pymupdf
import pytesseract
import pytest

from app.ocr.image_preprocessor import ImagePreprocessor
from app.ocr.ocr_engine import OCREngine

needs_tesseract = pytest.mark.skipif(
    shutil.which(pytesseract.pytesseract.tesseract_cmd) is None,
    reason="Tesseract is not installed",
)


def make_scanned_page(document, text):
    """Draw text, turn it into an image, and put it on a new page."""
    with pymupdf.open() as source:
        source.new_page().insert_text((72, 100), text, fontsize=24)
        picture = source[0].get_pixmap(dpi=200)

    page = document.new_page()
    page.insert_image(page.rect, pixmap=picture)
    return page


def test_preprocess_returns_black_and_white_image():
    image = np.full((50, 50, 3), 200, dtype=np.uint8)
    image[10:30, 10:30] = 40

    result = ImagePreprocessor().preprocess(image)

    assert result.shape == (50, 50)
    assert set(np.unique(result)) == {0, 255}


def test_preprocess_rejects_empty_image():
    with pytest.raises(ValueError):
        ImagePreprocessor().preprocess(np.array([]))


@needs_tesseract
def test_ocr_reads_scanned_page():
    expected = "Invoice Number 10045"

    with pymupdf.open() as document:
        page = make_scanned_page(document, expected)
        assert page.get_text().strip() == ""

        actual = OCREngine().extract_text(page)

    assert OCREngine.accuracy(expected, actual) >= 0.9
    assert "10045" in actual


@needs_tesseract
def test_ocr_blank_page_returns_no_text():
    with pymupdf.open() as document:
        assert OCREngine().extract_text(document.new_page()) == ""
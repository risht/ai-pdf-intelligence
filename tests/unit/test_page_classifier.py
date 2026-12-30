import pymupdf
import pytest

from app.ingestion.page_classifier import PageClassifier, IMAGE_COVERAGE_THRESHOLD


@pytest.mark.parametrize(
    "has_text, coverage, expected",
    [
        (True, 0, "digital"),
        (True, IMAGE_COVERAGE_THRESHOLD - 0.10, "digital"),
        (True, IMAGE_COVERAGE_THRESHOLD + 0.10, "mixed"),
        (False, 1.0, "scanned"),
        (False, 0.2, "scanned"),
        (False, 0, "blank"),
    ],
)
def test_classify_page(has_text, coverage, expected):
    with pymupdf.open() as document:
        page = document.new_page()

        if has_text:
            page.insert_text((72, 72), "This page contains digital text.")

        if coverage > 0:
            image = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, 100, 100))
            image.clear_with(200)
            rect = pymupdf.Rect(0, 0, page.rect.width, page.rect.height * coverage)
            page.insert_image(rect, pixmap=image, keep_proportion=False)

        assert PageClassifier().classify_page(page) == expected
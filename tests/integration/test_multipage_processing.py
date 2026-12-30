import pymupdf

from app.ingestion.page_classifier import PageClassifier
from app.ingestion.pdf_validator import PDFValidator


def test_multipage_processing(tmp_path):
    pdf_path = tmp_path / "multipage.pdf"

    with pymupdf.open() as document:
        document.new_page().insert_text((72, 72), "Invoice 1001")

        image = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, 100, 100))
        image.clear_with(200)
        scanned_page = document.new_page()
        scanned_page.insert_image(
            scanned_page.rect, pixmap=image, keep_proportion=False
        )

        document.new_page()
        document.save(pdf_path)

    validation = PDFValidator().validate(str(pdf_path))

    with pymupdf.open(pdf_path) as document:
        page_types = [PageClassifier().classify_page(page) for page in document]

    assert validation["is_valid"] is True
    assert page_types == ["digital", "scanned", "blank"]

import pytest
import pymupdf

from app.ingestion.pdf_loader import PDFLoader


def test_load_valid_pdf(tmp_path):
    # Arrange: Create a temporary valid PDF
    pdf_path = tmp_path / "sample.pdf"

    document = pymupdf.open()
    document.new_page()
    document.save(pdf_path)
    document.close()

    # Act: Load the PDF
    loaded_document = PDFLoader().load_pdf(str(pdf_path))

    # Assert: Verify the result
    assert loaded_document.page_count == 1

    loaded_document.close()


def test_load_missing_pdf(tmp_path):
    pdf_path = tmp_path / "missing.pdf"

    with pytest.raises(FileNotFoundError):
        PDFLoader().load_pdf(str(pdf_path))


def test_load_invalid_pdf(tmp_path):
    pdf_path = tmp_path / "invalid.pdf"
    pdf_path.write_text("This is not a valid PDF")

    with pytest.raises(pymupdf.FileDataError):
        PDFLoader().load_pdf(str(pdf_path))

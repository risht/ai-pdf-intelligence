import pytest
import pymupdf

from unittest.mock import MagicMock, patch

from app.ingestion.pdf_validator import PDFValidator


def test_validate_valid_pdf(tmp_path):
    # Arrange: Create a valid PDF
    pdf_path = tmp_path / "valid.pdf"

    document = pymupdf.open()
    document.new_page()
    document.save(pdf_path)
    document.close()

    # Act: Validate the PDF
    result = PDFValidator().validate(str(pdf_path))

    # Assert: Verify the result
    assert result["is_valid"] is True
    assert result["errors"] == []


def test_validate_missing_pdf(tmp_path):
    # Arrange: Define a PDF path that does not exist
    pdf_path = tmp_path / "missing.pdf"

    # Act: Validate the missing PDF
    result = PDFValidator().validate(str(pdf_path))

    # Assert: Verify the validation result
    assert result["is_valid"] is False
    assert result["errors"] == ["PDF file does not exist"]


def test_validate_directory_instead_of_file(tmp_path):
    # Arrange: Use a directory path
    directory_path = tmp_path / "documents"
    directory_path.mkdir()

    # Act: Validate the directory
    result = PDFValidator().validate(str(directory_path))

    # Assert: Verify the validation result
    assert result["is_valid"] is False
    assert result["errors"] == ["Provided path is not a file"]    

def test_validate_invalid_extension(tmp_path):
    # Arrange: Create a text file instead of a PDF
    file_path = tmp_path / "document.txt"
    file_path.write_text("This is not a PDF file")

    # Act: Validate the file
    result = PDFValidator().validate(str(file_path))

    # Assert: Verify the validation result
    assert result["is_valid"] is False
    assert result["errors"] == ["File does not have a PDF extension"]    

def test_validate_empty_pdf(tmp_path):
    # Arrange: Create an empty PDF file
    pdf_path = tmp_path / "empty.pdf"
    pdf_path.touch()

    # Act: Validate the empty PDF
    result = PDFValidator().validate(str(pdf_path))

    # Assert: Verify the validation result
    assert result["is_valid"] is False
    assert result["errors"] == ["PDF file is empty"]

def test_validate_corrupted_pdf(tmp_path):
    # Arrange: Create a corrupted PDF
    pdf_path = tmp_path / "corrupted.pdf"
    pdf_path.write_text("This is not a valid PDF document")

    # Act: Validate the PDF
    result = PDFValidator().validate(str(pdf_path))

    # Assert: Verify the validation result
    assert result["is_valid"] is False
    assert result["errors"] == [
        "PDF is corrupted or cannot be opened"
    ]

def test_validate_encrypted_pdf(tmp_path):
    # Arrange: Create an encrypted PDF
    pdf_path = tmp_path / "encrypted.pdf"

    document = pymupdf.open()
    document.new_page()

    document.save(
        pdf_path,
        encryption=pymupdf.PDF_ENCRYPT_AES_256,
        owner_pw="owner123",
        user_pw="user123"
    )

    document.close()

    # Act: Validate the encrypted PDF
    result = PDFValidator().validate(str(pdf_path))

    # Assert: Verify the validation result
    assert result["is_valid"] is False
    assert result["errors"] == [
        "PDF is encrypted or password-protected"
    ]    

def test_validate_zero_page_pdf(tmp_path):
    # Arrange: Create a non-empty file
    pdf_path = tmp_path / "zero_page.pdf"
    pdf_path.write_text("Mock PDF content")

    mock_document = MagicMock()
    mock_document.is_pdf = True
    mock_document.is_encrypted = False
    mock_document.page_count = 0

    # Act: Mock PyMuPDF document opening
    with patch("app.ingestion.pdf_validator.pymupdf.open") as mock_open:
        mock_open.return_value = mock_document

        result = PDFValidator().validate(str(pdf_path))

    # Assert: Verify zero-page validation
    assert result["is_valid"] is False
    assert result["errors"] == ["PDF contains no pages"]

    mock_document.close.assert_called_once()    
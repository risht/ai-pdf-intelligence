import pymupdf

from app.ingestion.pdf_metadata import PDFMetadataExtractor


def test_extract_pdf_metadata(tmp_path):
    # Arrange: Create a PDF with metadata
    pdf_path = tmp_path / "metadata_sample.pdf"

    document = pymupdf.open()
    document.new_page()

    document.set_metadata({
        "title": "AI Document Intelligence",
        "author": "QA Engineering",
        "subject": "PDF Metadata Testing",
        "creator": "Test Application"
    })

    document.save(pdf_path)
    document.close()

    # Act: Open PDF and extract metadata
    document = pymupdf.open(pdf_path)

    metadata = PDFMetadataExtractor().extract_metadata(document)

    # Assert: Verify extracted values
    assert metadata["title"] == "AI Document Intelligence"
    assert metadata["author"] == "QA Engineering"
    assert metadata["subject"] == "PDF Metadata Testing"
    assert metadata["creator"] == "Test Application"
    assert metadata["page_count"] == 1
    assert metadata["pdf_version"] is not None

    document.close()


def test_extract_metadata_from_pdf_without_metadata(tmp_path):
    # Arrange: Create a PDF without custom metadata
    pdf_path = tmp_path / "empty_metadata.pdf"

    document = pymupdf.open()
    document.new_page()
    document.save(pdf_path)
    document.close()

    # Act
    document = pymupdf.open(pdf_path)

    metadata = PDFMetadataExtractor().extract_metadata(document)

    # Assert
    assert metadata["page_count"] == 1
    assert metadata["title"] == ""
    assert metadata["author"] == ""

    document.close()

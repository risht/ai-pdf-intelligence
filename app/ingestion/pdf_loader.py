import logging
from pathlib import Path

import pymupdf  # PyMuPDF


logger = logging.getLogger(__name__)


class PDFLoader:

    def load_pdf(self, file_path: str):
        pdf_path = Path(file_path)

        if not pdf_path.exists():
            raise FileNotFoundError(f"PDF file not found: {file_path}")

        if not pdf_path.is_file():
            raise ValueError(f"Provided path is not a file: {file_path}")

        try:
            document = pymupdf.open(pdf_path)

            if not document.is_pdf:
                document.close()
                raise ValueError(f"Invalid PDF file: {file_path}")

            logger.info("Successfully loaded PDF: %s", pdf_path.name)

            return document

        except Exception:
            logger.exception("Failed to load PDF: %s", pdf_path)
            raise

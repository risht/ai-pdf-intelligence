import logging
from pathlib import Path

import pymupdf

logger = logging.getLogger(__name__)


class PDFValidator:

    def validate(self, file_path: str) -> dict:
        pdf_path = Path(file_path)
        errors = []

        # 1. Check whether the file exists
        if not pdf_path.exists():
            errors.append("PDF file does not exist")
            return self._result(False, errors)

        # 2. Check whether the path points to a file
        if not pdf_path.is_file():
            errors.append("Provided path is not a file")
            return self._result(False, errors)

        # 3. Check the file extension
        if pdf_path.suffix.lower() != ".pdf":
            errors.append("File does not have a PDF extension")
            return self._result(False, errors)

        # 4. Check whether the file is empty
        if pdf_path.stat().st_size == 0:
            errors.append("PDF file is empty")
            return self._result(False, errors)

        document = None

        try:
            # 5. Attempt to open the PDF
            document = pymupdf.open(pdf_path)

            if not document.is_pdf:
                errors.append("File is not a valid PDF")
                return self._result(False, errors)

            # 6. Check encryption
            if document.is_encrypted:
                errors.append("PDF is encrypted or password-protected")
                return self._result(False, errors)

            # 7. Check page count
            if document.page_count == 0:
                errors.append("PDF contains no pages")
                return self._result(False, errors)

            logger.info("PDF validation successful: %s", pdf_path.name)

            return self._result(True, errors)

        except Exception:
            logger.exception("PDF validation failed: %s", pdf_path)
            errors.append("PDF is corrupted or cannot be opened")
            return self._result(False, errors)

        finally:
            if document is not None:
                document.close()

    @staticmethod
    def _result(is_valid: bool, errors: list) -> dict:
        return {
            "is_valid": is_valid,
            "errors": errors
        }
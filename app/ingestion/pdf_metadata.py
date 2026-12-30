
import logging

logger = logging.getLogger(__name__)


class PDFMetadataExtractor:

    def extract_metadata(self, document):

        try:
            metadata = document.metadata

            extracted_metadata = {
                "title": metadata.get("title"),
                "author": metadata.get("author"),
                "subject": metadata.get("subject"),
                "creator": metadata.get("creator"),
                "producer": metadata.get("producer"),
                "creation_date": metadata.get("creationDate"),
                "modification_date": metadata.get("modDate"),
                "page_count": document.page_count,
                "pdf_version": metadata.get("format")
            }

            logger.info(
                "Successfully extracted metadata from PDF"
            )

            return extracted_metadata

        except Exception:
            logger.exception("Failed to extract PDF metadata")
            raise

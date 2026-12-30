from dataclasses import asdict, dataclass, field

import pymupdf

from app.extraction.invoice_extractor import Invoice, InvoiceExtractor
from app.extraction.table_extractor import LineItem, TableExtractor
from app.ingestion.pdf_validator import PDFValidator
from app.ocr.page_processor import PageProcessor


@dataclass
class ExtractionResult:
    invoice: Invoice
    line_items: list[LineItem] = field(default_factory=list)
    page_types: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)


class DocumentExtractor:

    def __init__(self):
        self.validator = PDFValidator()
        self.page_processor = PageProcessor()
        self.invoice_extractor = InvoiceExtractor()
        self.table_extractor = TableExtractor()

    def extract(self, file_path: str) -> ExtractionResult:
        # 1. Stop early if the PDF is not usable
        validation = self.validator.validate(file_path)
        if not validation["is_valid"]:
            raise ValueError("; ".join(validation["errors"]))

        texts, page_types, line_items = [], [], []

        # 2. Read every page
        with pymupdf.open(file_path) as document:
            for page in document:
                result = self.page_processor.process(page)
                texts.append(result["text"])
                page_types.append(result["page_type"])
                line_items.extend(self.table_extractor.extract(page))

        # 3. Combine everything into one result
        return ExtractionResult(
            invoice=self.invoice_extractor.extract("\n".join(texts)),
            line_items=line_items,
            page_types=page_types,
        )
from pathlib import Path

from app.extraction.document_extractor import DocumentExtractor
from app.validation.invoice_validator import InvoiceValidator


class AgentTools:

    def __init__(self, pipeline, input_dir: str = "data/input"):
        self.pipeline = pipeline
        self.input_dir = Path(input_dir)
        self.extractor = DocumentExtractor()
        self.validator = InvoiceValidator()

    def search_documents(self, question: str) -> str:
        """Answer a question using the stored documents."""
        answer = self.pipeline.ask(question)
        lines = [answer.text]
        lines += [
            f"Source: {source.source}, page {source.page_number}"
            for source in answer.sources
        ]
        return "\n".join(lines)

    def check_invoice(self, file_name: str) -> str:
        """Extract an invoice and report any problems in it."""
        # Keep only the file name, so the agent cannot open other folders
        path = self.input_dir / Path(file_name).name

        try:
            result = self.extractor.extract(str(path))
        except ValueError as error:
            return f"Could not check {path.name}: {error}"

        report = self.validator.validate(result)
        invoice = result.invoice
        lines = [
            f"Invoice {path.name}: {'VALID' if report.is_valid else 'NOT VALID'}",
            f"Number: {invoice.invoice_number}",
            f"Date: {invoice.date}",
            f"Vendor: {invoice.vendor}",
            f"Total: {invoice.total}",
        ]
        lines += [
            f"{issue.problem.upper()}: {issue.message}" for issue in report.issues
        ]
        return "\n".join(lines)
import re
from dataclasses import dataclass


@dataclass
class Invoice:
    invoice_number: str | None = None
    date: str | None = None
    vendor: str | None = None
    total: float | None = None


class InvoiceExtractor:

    # Each pattern must start at the beginning of a line, so that
    # "Subtotal" is not read as "Total" or "Due Date" as "Date".
    PATTERNS = {
        "invoice_number": r"Invoice\s*(?:Number|No\.?|#)[ \t]*:?[ \t]*([A-Z0-9][A-Z0-9/-]*)",
        "date": r"(?:Invoice\s+)?Date[ \t]*:?[ \t]*(\d{2}[-/]\d{2}[-/]\d{4})",
        "vendor": r"Vendor[ \t]*:?[ \t]*(\S.*)",
        "total": r"(?:Grand\s+)?Total[ \t]*:?[ \t]*(?:Rs\.?|INR|₹)?[ \t]*(\d[\d,]*(?:\.\d{1,2})?)",
    }

    def extract(self, text: str) -> Invoice:
        values = {}

        for field, pattern in self.PATTERNS.items():
            match = re.search(
                r"^[ \t]*" + pattern, text, re.IGNORECASE | re.MULTILINE
            )
            values[field] = match.group(1).strip() if match else None

        if values["total"] is not None:
            values["total"] = float(values["total"].replace(",", ""))

        return Invoice(**values)
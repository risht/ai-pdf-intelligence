import json
from dataclasses import asdict
from pathlib import Path

from app.validation.document_comparator import Discrepancy
from app.validation.invoice_validator import ValidationReport


class ReportWriter:

    def write(
        self,
        output_path: str,
        validation: ValidationReport,
        discrepancies: list[Discrepancy] | None = None,
    ) -> dict:
        report = validation.to_dict()

        # None means that no comparison was done
        if discrepancies is not None:
            report["matches"] = not discrepancies
            report["discrepancies"] = [asdict(item) for item in discrepancies]

        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        return report
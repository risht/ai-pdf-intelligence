import logging
from unittest.mock import MagicMock

import pymupdf
import pytest

from app.rag.rag_pipeline import RAGPipeline
from app.security.redactor import redact

# Public test numbers, not real people's details
CARD = "4111 1111 1111 1111"
AADHAAR = "9999 4105 7058"
PAN = "ABCDE1234F"


@pytest.mark.parametrize(
    "text, expected",
    [
        (f"Card: {CARD}.", "Card: [CARD]."),
        ("Card: 4111111111111111", "Card: [CARD]"),
        (f"Aadhaar: {AADHAAR}", "Aadhaar: [AADHAAR]"),
        (f"PAN: {PAN}", "PAN: [PAN]"),
    ],
)
def test_sensitive_numbers_are_hidden(text, expected):
    assert redact(text) == expected


@pytest.mark.parametrize(
    "text",
    [
        "Invoice Number: INV-10045, Total: 8,450.00",
        "Years: 2024 2025 2026",
        "Order 4111 1111 1111 1112",
        "Date: 30-12-2026",
    ],
)
def test_ordinary_numbers_are_kept(text):
    assert redact(text) == text


def test_sensitive_numbers_are_not_stored_or_logged(tmp_path, caplog):
    path = tmp_path / "employee.pdf"
    with pymupdf.open() as document:
        page = document.new_page()
        for number, line in enumerate(
            ["Leave policy", f"Card: {CARD}", f"Aadhaar: {AADHAAR}", f"PAN: {PAN}"]
        ):
            page.insert_text((72, 72 + number * 20), line)
        document.save(path)
    store = MagicMock()

    with caplog.at_level(logging.DEBUG):
        RAGPipeline(store, MagicMock()).add_document(str(path))

    stored = " ".join(chunk.text for chunk in store.add.call_args.args[0])
    assert "Leave policy" in stored
    for secret in (CARD, AADHAAR, PAN):
        assert secret not in stored
        assert secret not in caplog.text

from unittest.mock import MagicMock

import pymupdf
import pytest

from app.agent.tools import AgentTools
from app.rag.rag_pipeline import Answer
from app.rag.vector_store import SearchResult


def make_invoice(path, date="30-12-2026"):
    lines = [
        "Invoice Number: INV-10045",
        f"Date: {date}",
        "Vendor: ABC Traders",
        "Total: 8,450.00",
    ]
    with pymupdf.open() as document:
        page = document.new_page()
        for number, line in enumerate(lines):
            page.insert_text((50, 80 + number * 30), line, fontsize=14)
        document.save(path)


@pytest.fixture
def tools(tmp_path):
    folder = tmp_path / "input"
    folder.mkdir()
    return AgentTools(MagicMock(), input_dir=str(folder))


def test_search_returns_answer_with_source(tools):
    source = SearchResult("The maximum bet is 500", 1, "rules.pdf", 0.8)
    tools.pipeline.ask.return_value = Answer("500 coins [1].", [source])

    result = tools.search_documents("What is the maximum bet?")

    assert result == "500 coins [1].\nSource: rules.pdf, page 1"


def test_valid_invoice(tools):
    make_invoice(tools.input_dir / "good.pdf")

    result = tools.check_invoice("good.pdf")

    assert "Invoice good.pdf: VALID" in result
    assert "Total: 8450.0" in result


def test_invoice_with_impossible_date(tools):
    make_invoice(tools.input_dir / "bad.pdf", date="45-13-2026")

    result = tools.check_invoice("bad.pdf")

    assert "NOT VALID" in result
    assert "INCORRECT: 45-13-2026 is not a real date" in result


def test_missing_file_gives_message_and_no_crash(tools):
    result = tools.check_invoice("missing.pdf")

    assert result == "Could not check missing.pdf: PDF file does not exist"


def test_files_outside_input_folder_cannot_be_opened(tools, tmp_path):
    make_invoice(tmp_path / "secret.pdf")

    result = tools.check_invoice("../secret.pdf")

    assert "PDF file does not exist" in result
from unittest.mock import MagicMock, patch

import pytest

from app.agent.document_agent import DocumentAgent
from app.rag.llm_client import OllamaClient


def make_agent(tool, arguments):
    llm = MagicMock()
    llm.choose_tool.return_value = (tool, arguments)
    tools = MagicMock()
    tools.search_documents.return_value = "Search answer"
    tools.check_invoice.return_value = "Invoice answer"
    return DocumentAgent(llm, tools)


def test_question_uses_search():
    agent = make_agent("search_documents", {"question": "changed by the model"})

    answer = agent.ask("What is the maximum bet?")

    assert answer.text == "Search answer"
    assert answer.tool == "search_documents"
    agent.tools.search_documents.assert_called_once_with("What is the maximum bet?")
    agent.tools.check_invoice.assert_not_called()


def test_invoice_request_uses_invoice_tool():
    agent = make_agent("check_invoice", {"file_name": "bad.pdf"})

    answer = agent.ask("Check bad.pdf")

    assert answer.text == "Invoice answer"
    assert answer.tool == "check_invoice"
    agent.tools.check_invoice.assert_called_once_with("bad.pdf")
    agent.tools.search_documents.assert_not_called()


@pytest.mark.parametrize(
    "tool, arguments",
    [
        (None, {}),
        ("delete_all_files", {}),
        ("check_invoice", {}),
    ],
)
def test_bad_tool_choice_falls_back_to_search(tool, arguments):
    answer = make_agent(tool, arguments).ask("Hello")

    assert answer.tool == "search_documents"


@pytest.mark.parametrize(
    "message, expected",
    [
        (
            {"content": "", "tool_calls": [{"function": {
                "name": "check_invoice", "arguments": {"file_name": "a.pdf"}}}]},
            ("check_invoice", {"file_name": "a.pdf"}),
        ),
        ({"content": "Hello"}, (None, {})),
    ],
)
def test_client_reads_tool_choice(message, expected):
    response = MagicMock(status_code=200, ok=True)
    response.json.return_value = {"message": message}

    with patch("app.rag.llm_client.requests.post", return_value=response):
        assert OllamaClient().choose_tool("Check a.pdf", "Choose", []) == expected
from unittest.mock import MagicMock

import pymupdf
import pytest
from fastapi.testclient import TestClient

from app.api import server
from app.api.server import Services, app, get_services
from app.rag.llm_client import LLMError
from app.rag.rag_pipeline import Answer


def make_pdf(*lines):
    with pymupdf.open() as document:
        page = document.new_page()
        for number, line in enumerate(lines):
            page.insert_text((50, 80 + number * 30), line, fontsize=14)
        return document.tobytes()


def upload(name, content):
    return {"file": (name, content, "application/pdf")}


@pytest.fixture
def services(tmp_path):
    pipeline = MagicMock()
    pipeline.add_document.return_value = 3
    pipeline.ask.return_value = Answer("The maximum bet is 500 coins.")
    llm = MagicMock()
    llm.choose_tool.return_value = ("search_documents", {})
    llm.generate.side_effect = lambda prompt: "Rewritten question"
    return Services(pipeline, llm, input_dir=str(tmp_path / "input"))


@pytest.fixture
def client(services):
    # Use the fake services instead of the real AI model
    app.dependency_overrides[get_services] = lambda: services
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_health(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_upload_document(client, services):
    response = client.post("/documents", files=upload("rules.pdf", make_pdf("Hi")))

    assert response.status_code == 201
    assert response.json() == {"file_name": "rules.pdf", "chunks": 3}
    assert (services.input_dir / "rules.pdf").exists()


def test_upload_wrong_file_type(client):
    response = client.post("/documents", files=upload("notes.txt", b"hello"))

    assert response.status_code == 415


def test_upload_too_large(client, monkeypatch):
    monkeypatch.setattr(server, "MAX_FILE_SIZE", 10)

    response = client.post("/documents", files=upload("big.pdf", b"x" * 11))

    assert response.status_code == 413


def test_unreadable_document_is_not_kept(client, services):
    services.pipeline.add_document.side_effect = ValueError("PDF is corrupted")

    response = client.post("/documents", files=upload("bad.pdf", b"broken"))

    assert response.status_code == 422
    assert response.json()["detail"] == "PDF is corrupted"
    assert not (services.input_dir / "bad.pdf").exists()


@pytest.mark.parametrize("name", ["../../evil.pdf", "..\\..\\evil.pdf"])
def test_upload_cannot_leave_input_folder(client, services, name):
    response = client.post("/documents", files=upload(name, make_pdf("Hi")))

    assert response.json()["file_name"] == "evil.pdf"
    assert (services.input_dir / "evil.pdf").exists()


def test_chat_returns_answer_and_tool(client):
    response = client.post(
        "/chat", json={"question": "What is the maximum bet?", "session_id": "a"}
    )

    assert response.status_code == 200
    assert response.json() == {
        "answer": "The maximum bet is 500 coins.",
        "tool": "search_documents",
        "understood_as": "What is the maximum bet?",
    }


@pytest.mark.parametrize("question", ["", "   ", "x" * 1001])
def test_chat_rejects_bad_questions(client, question):
    response = client.post("/chat", json={"question": question, "session_id": "a"})

    assert response.status_code == 422


def test_users_do_not_share_history(client):
    client.post("/chat", json={"question": "First question", "session_id": "a"})

    other = client.post("/chat", json={"question": "Hello", "session_id": "b"})
    same = client.post("/chat", json={"question": "Hello", "session_id": "a"})

    assert other.json()["understood_as"] == "Hello"
    assert same.json()["understood_as"] == "Rewritten question"


def test_chat_when_ollama_is_not_running(client, services):
    services.llm.choose_tool.side_effect = LLMError("Ollama is not running")

    response = client.post("/chat", json={"question": "Hello", "session_id": "a"})

    assert response.status_code == 503
    assert response.json()["detail"] == "Ollama is not running"


def test_check_invoice_reports_wrong_date(client):
    pdf = make_pdf(
        "Invoice Number: INV-10045",
        "Date: 45-13-2026",
        "Vendor: ABC Traders",
        "Total: 8,450.00",
    )

    response = client.post("/invoices/check", files=upload("invoice.pdf", pdf))

    body = response.json()
    assert response.status_code == 200
    assert body["invoice"]["total"] == 8450.0
    assert body["validation"]["is_valid"] is False
    assert body["validation"]["issues"][0]["field"] == "date"
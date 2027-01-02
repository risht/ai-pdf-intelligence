from unittest.mock import MagicMock, patch

import pytest
import requests

from app.rag.llm_client import LLMError, OllamaClient

POST = "app.rag.llm_client.requests.post"


def test_returns_answer_from_model():
    response = MagicMock(status_code=200, ok=True)
    response.json.return_value = {"message": {"content": " The total is 8450. "}}

    with patch(POST, return_value=response) as post:
        answer = OllamaClient(model="test-model").generate("What is the total?")

    assert answer == "The total is 8450."

    sent = post.call_args.kwargs["json"]
    assert sent["model"] == "test-model"
    assert sent["messages"][0]["content"] == "What is the total?"
    assert sent["options"]["temperature"] == 0


@pytest.mark.parametrize(
    "error, message",
    [
        (requests.ConnectionError(), "not running"),
        (requests.Timeout(), "too long"),
    ],
)
def test_connection_problems_give_clear_errors(error, message):
    with patch(POST, side_effect=error):
        with pytest.raises(LLMError, match=message):
            OllamaClient().generate("Hello")


@pytest.mark.parametrize(
    "status, message",
    [(404, "ollama pull"), (500, "returned an error")],
)
def test_error_responses_give_clear_errors(status, message):
    response = MagicMock(status_code=status, ok=False, text="failed")

    with patch(POST, return_value=response):
        with pytest.raises(LLMError, match=message):
            OllamaClient().generate("Hello")


def test_schema_is_sent_to_the_model():
    response = MagicMock(status_code=200, ok=True)
    response.json.return_value = {"message": {"content": "{}"}}

    with patch(POST, return_value=response) as post:
        OllamaClient().generate("Hello", schema={"type": "object"})

    assert post.call_args.kwargs["json"]["format"] == {"type": "object"}
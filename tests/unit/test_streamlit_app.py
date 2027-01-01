from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
import requests
from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).parents[2] / "app" / "ui" / "streamlit_app.py")


@pytest.fixture
def page():
    page = AppTest.from_file(APP, default_timeout=30).run()
    assert not page.exception
    return page


def texts(page):
    return [message.markdown[0].value for message in page.chat_message]


def test_question_and_answer_are_shown(page):
    response = MagicMock(ok=True, status_code=200)
    response.json.return_value = {
        "answer": "500 coins [1].",
        "tool": "search_documents",
        "understood_as": "What is the maximum bet?",
    }

    with patch("requests.post", return_value=response) as post:
        page.chat_input[0].set_value("What is the maximum bet?").run()

    assert texts(page) == ["What is the maximum bet?", "500 coins [1]."]
    assert post.call_args.kwargs["json"]["question"] == "What is the maximum bet?"


def test_clear_message_when_api_is_not_running(page):
    with patch("requests.post", side_effect=requests.ConnectionError()):
        page.chat_input[0].set_value("Hello").run()

    assert page.error[0].value == "The API is not running. Start it and try again."


def test_api_error_is_shown(page):
    response = MagicMock(ok=False, status_code=503)
    response.json.return_value = {"detail": "Ollama is not running"}

    with patch("requests.post", return_value=response):
        page.chat_input[0].set_value("Hello").run()

    assert page.error[0].value == "Ollama is not running"
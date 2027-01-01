from unittest.mock import MagicMock

import pytest

from app.chat.chat_session import ChatSession
from app.rag.rag_pipeline import Answer


@pytest.fixture
def pipeline():
    pipeline = MagicMock()
    pipeline.ask.return_value = Answer("The minimum bet is 10 coins [1].")
    return pipeline


@pytest.fixture
def llm():
    llm = MagicMock()
    llm.generate.return_value = "What is the maximum bet?"
    return llm


def test_first_question_is_not_rewritten(pipeline, llm):
    ChatSession(pipeline, llm).ask("What is the minimum bet?")

    pipeline.ask.assert_called_once_with("What is the minimum bet?")
    llm.generate.assert_not_called()


def test_follow_up_is_rewritten_using_history(pipeline, llm):
    chat = ChatSession(pipeline, llm)
    chat.ask("What is the minimum bet?")

    chat.ask("And the maximum?")

    assert chat.searched_for == "What is the maximum bet?"
    pipeline.ask.assert_called_with("What is the maximum bet?")
    prompt = llm.generate.call_args.args[0]
    assert "What is the minimum bet?" in prompt
    assert "And the maximum?" in prompt


def test_only_recent_turns_are_kept(pipeline, llm):
    chat = ChatSession(pipeline, llm, max_turns=2)

    for number in range(5):
        chat.ask(f"Question {number}")

    assert len(chat.history) == 2


def test_empty_rewrite_uses_original_question(pipeline, llm):
    llm.generate.return_value = "  "
    chat = ChatSession(pipeline, llm)
    chat.ask("What is the minimum bet?")

    chat.ask("And the maximum?")

    pipeline.ask.assert_called_with("And the maximum?")


def test_clear_removes_history(pipeline, llm):
    chat = ChatSession(pipeline, llm)
    chat.ask("What is the minimum bet?")

    chat.clear()
    chat.ask("And the maximum?")

    llm.generate.assert_not_called()

def test_message_with_file_name_is_never_rewritten(pipeline, llm):
    chat = ChatSession(pipeline, llm)
    chat.ask("What is the maximum bet?")

    chat.ask("Check good_invoice.PDF")

    pipeline.ask.assert_called_with("Check good_invoice.PDF")
    llm.generate.assert_not_called()
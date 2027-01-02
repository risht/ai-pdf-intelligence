from unittest.mock import MagicMock

import pymupdf
import pytest

from app.rag.rag_pipeline import NOT_FOUND, RAGPipeline
from app.rag.vector_store import SearchResult

RESULTS = [
    SearchResult("The total is 8450", 1, "invoice.pdf", 0.8),
    SearchResult("The vendor is ABC Traders", 2, "invoice.pdf", 0.5),
]


def make_pipeline(results=RESULTS, reply="The total is 8450 [1]."):
    store = MagicMock()
    store.search.return_value = results
    llm = MagicMock()
    llm.generate.return_value = reply
    return RAGPipeline(store, llm)


def test_answer_has_page_of_cited_source():
    answer = make_pipeline().ask("What is the total?")

    assert answer.text == "The total is 8450 [1]."
    assert [source.page_number for source in answer.sources] == [1]


def test_prompt_contains_context_and_question():
    pipeline = make_pipeline()

    pipeline.ask("What is the total?")

    prompt = pipeline.llm.generate.call_args.args[0]
    assert "[1] The total is 8450" in prompt
    assert "[2] The vendor is ABC Traders" in prompt
    assert "What is the total?" in prompt


def test_weak_matches_do_not_reach_the_model():
    weak = [SearchResult("Unrelated text", 1, "invoice.pdf", 0.02)]
    pipeline = make_pipeline(results=weak)

    answer = pipeline.ask("Who won the match?")

    assert answer.text == NOT_FOUND
    assert answer.sources == []
    pipeline.llm.generate.assert_not_called()


def test_invented_source_number_is_ignored():
    answer = make_pipeline(reply="The total is 8450 [7].").ask("What is the total?")

    assert answer.sources == []


def test_add_document_stores_chunks_with_page_numbers(tmp_path):
    path = tmp_path / "rules.pdf"
    with pymupdf.open() as document:
        document.new_page().insert_text((72, 72), "First page")
        document.new_page().insert_text((72, 72), "Second page")
        document.save(path)
    pipeline = make_pipeline()

    assert pipeline.add_document(str(path)) == 2

    chunks = pipeline.vector_store.add.call_args.args[0]
    assert [(chunk.text, chunk.page_number) for chunk in chunks] == [
        ("First page", 1),
        ("Second page", 2),
    ]


def test_blank_pdf_raises_error(tmp_path):
    path = tmp_path / "blank.pdf"
    with pymupdf.open() as document:
        document.new_page()
        document.save(path)

    with pytest.raises(ValueError, match="No text was found"):
        make_pipeline().add_document(str(path))


def test_answer_keeps_all_text_the_model_saw():
    answer = make_pipeline().ask("What is the total?")

    assert answer.context == ["The total is 8450", "The vendor is ABC Traders"]
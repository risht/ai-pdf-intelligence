import pytest

from app.rag.chunker import Chunk, TextChunker


def test_short_page_becomes_one_chunk():
    chunks = TextChunker().split(["Total is 8450"], "invoice.pdf")

    assert chunks == [Chunk("Total is 8450", 1, "invoice.pdf")]


def test_long_page_is_split_with_overlap():
    page = "one two three four five six seven"

    chunks = TextChunker(chunk_size=4, overlap=1).split([page], "a.pdf")

    assert [chunk.text for chunk in chunks] == [
        "one two three four",
        "four five six seven",
    ]


def test_page_numbers_are_kept_and_blank_pages_skipped():
    chunks = TextChunker().split(["First page", "", "Third page"], "a.pdf")

    assert [chunk.page_number for chunk in chunks] == [1, 3]


@pytest.mark.parametrize("size, overlap", [(0, 0), (10, 10), (10, -1)])
def test_invalid_settings_raise_error(size, overlap):
    with pytest.raises(ValueError):
        TextChunker(chunk_size=size, overlap=overlap)
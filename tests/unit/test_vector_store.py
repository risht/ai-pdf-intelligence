import pytest

from app.rag.chunker import Chunk
from app.rag.vector_store import VectorStore


class FakeEmbedder:
    """Counts a few known words, so tests are fast and need no AI model."""

    WORDS = ["total", "vendor", "date"]

    def embed(self, texts):
        return [
            [text.lower().count(word) + 0.01 for word in self.WORDS]
            for text in texts
        ]


@pytest.fixture
def store(tmp_path):
    return VectorStore(FakeEmbedder(), path=str(tmp_path / "db"))


CHUNKS = [
    Chunk("The total is 8450", 1, "invoice.pdf"),
    Chunk("The vendor is ABC Traders", 2, "invoice.pdf"),
    Chunk("The date is 30-12-2026", 3, "invoice.pdf"),
]


def test_search_returns_best_match_with_page(store):
    store.add(CHUNKS)

    best = store.search("Who is the vendor?")[0]

    assert best.text == "The vendor is ABC Traders"
    assert best.page_number == 2
    assert best.source == "invoice.pdf"


def test_top_k_limits_results(store):
    store.add(CHUNKS)

    assert len(store.search("total", top_k=2)) == 2


def test_adding_same_file_again_replaces_it(store):
    store.add(CHUNKS)
    store.add(CHUNKS[:1])

    assert store.collection.count() == 1


def test_empty_store_returns_no_results(store):
    assert store.search("total") == []


def test_empty_question_raises_error(store):
    with pytest.raises(ValueError):
        store.search("   ")
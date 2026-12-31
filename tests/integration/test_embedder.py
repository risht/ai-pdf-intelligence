import pytest

from app.rag.embedder import Embedder


@pytest.fixture(scope="module")
def embedder():
    # Load the model once and share it, because loading is slow
    return Embedder()


def similarity(first, second):
    return sum(a * b for a, b in zip(first, second))


def test_each_text_gets_384_numbers(embedder):
    vectors = embedder.embed(["Total amount", "Vendor name"])

    assert len(vectors) == 2
    assert all(len(vector) == 384 for vector in vectors)


def test_similar_meaning_scores_higher(embedder):
    question, related, unrelated = embedder.embed([
        "How much do I have to pay?",
        "The total amount due is 8450 rupees.",
        "The weather is sunny today.",
    ])

    assert similarity(question, related) > similarity(question, unrelated)


def test_empty_list_returns_empty_list(embedder):
    assert embedder.embed([]) == []
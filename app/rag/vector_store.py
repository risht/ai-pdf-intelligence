from dataclasses import dataclass

import chromadb

from app.rag.chunker import Chunk


@dataclass
class SearchResult:
    text: str
    page_number: int
    source: str
    score: float  # closer to 1 means closer in meaning


class VectorStore:

    def __init__(self, embedder, path: str = "data/vector_db"):
        self.embedder = embedder
        client = chromadb.PersistentClient(path=path)
        self.collection = client.get_or_create_collection(
            name="documents",
            metadata={"hnsw:space": "cosine"},
        )

    def add(self, chunks: list[Chunk]) -> None:
        if not chunks:
            return

        # Remove old chunks first, so adding a file again does not duplicate it
        for source in {chunk.source for chunk in chunks}:
            self.collection.delete(where={"source": source})

        self.collection.add(
            ids=[f"{chunk.source}-{i}" for i, chunk in enumerate(chunks)],
            documents=[chunk.text for chunk in chunks],
            embeddings=self.embedder.embed([chunk.text for chunk in chunks]),
            metadatas=[
                {"source": chunk.source, "page_number": chunk.page_number}
                for chunk in chunks
            ],
        )

    def search(self, question: str, top_k: int = 3) -> list[SearchResult]:
        if not question.strip():
            raise ValueError("Question is empty")

        if self.collection.count() == 0:
            return []

        found = self.collection.query(
            query_embeddings=self.embedder.embed([question]),
            n_results=min(top_k, self.collection.count()),
        )

        return [
            SearchResult(
                text=text,
                page_number=metadata["page_number"],
                source=metadata["source"],
                score=round(1 - distance, 3),
            )
            for text, metadata, distance in zip(
                found["documents"][0],
                found["metadatas"][0],
                found["distances"][0],
            )
        ]
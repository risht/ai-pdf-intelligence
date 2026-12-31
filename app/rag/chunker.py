from dataclasses import dataclass


@dataclass
class Chunk:
    text: str
    page_number: int
    source: str


class TextChunker:

    def __init__(self, chunk_size: int = 150, overlap: int = 30):
        if chunk_size <= 0:
            raise ValueError("chunk_size must be more than zero")
        if not 0 <= overlap < chunk_size:
            raise ValueError("overlap must be smaller than chunk_size")

        self.chunk_size = chunk_size
        self.overlap = overlap

    def split(self, pages: list[str], source: str) -> list[Chunk]:
        """Split each page into overlapping groups of words."""
        chunks = []
        step = self.chunk_size - self.overlap

        for page_number, text in enumerate(pages, start=1):
            words = text.split()

            for start in range(0, len(words), step):
                piece = words[start:start + self.chunk_size]
                chunks.append(Chunk(" ".join(piece), page_number, source))

                # This piece already reached the end of the page
                if start + self.chunk_size >= len(words):
                    break

        return chunks
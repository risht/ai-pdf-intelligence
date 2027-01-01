"""Ask questions about a PDF: python ask_pdf.py [path to a PDF]"""
import sys
from pathlib import Path

import pymupdf

from app.chat.chat_session import ChatSession
from app.rag.embedder import Embedder
from app.rag.llm_client import OllamaClient
from app.rag.rag_pipeline import RAGPipeline
from app.rag.vector_store import VectorStore

SAMPLE = "data/input/sample_rules.pdf"
PAGES = [
    "Star Quest game rules. The minimum bet is 10 coins "
    "and the maximum bet is 500 coins.",
    "Bonus round. Three bonus symbols start the bonus round "
    "and give the player 12 free spins.",
    "Payouts. Five star symbols pay 50 times the bet. "
    "A malfunction cancels all pays and plays.",
]


def create_sample():
    """Make a small game rules PDF with invented rules."""
    Path(SAMPLE).parent.mkdir(parents=True, exist_ok=True)
    with pymupdf.open() as document:
        for text in PAGES:
            page = document.new_page()
            page.insert_textbox(pymupdf.Rect(50, 50, 550, 300), text, fontsize=14)
        document.save(SAMPLE)
    return SAMPLE


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else create_sample()

    llm = OllamaClient()
    pipeline = RAGPipeline(VectorStore(Embedder()), llm)
    print(f"Added {pipeline.add_document(path)} chunks from {path}")
    chat = ChatSession(pipeline, llm)

    while question := input("\nQuestion (press Enter to stop): ").strip():
        answer = chat.ask(question)
        if chat.searched_for != question:
            print(f"  Searched for: {chat.searched_for}")
        print("\n" + answer.text)
        for source in answer.sources:
            print(f"  Source: {source.source}, page {source.page_number}")

if __name__ == "__main__":
    main()
"""Chat with the agent: python run_agent.py"""
from pathlib import Path

import pymupdf

from app.agent.document_agent import DocumentAgent
from app.agent.tools import AgentTools
from app.chat.chat_session import ChatSession
from app.rag.embedder import Embedder
from app.rag.llm_client import LLMError, OllamaClient
from app.rag.rag_pipeline import RAGPipeline
from app.rag.vector_store import VectorStore
from ask_pdf import create_sample

INPUT = Path("data/input")


def create_invoice(name, date):
    """Make a small invoice PDF with invented values."""
    lines = [
        "Invoice Number: INV-10045",
        f"Date: {date}",
        "Vendor: ABC Traders",
        "Total: 8,450.00",
    ]
    with pymupdf.open() as document:
        page = document.new_page()
        for number, line in enumerate(lines):
            page.insert_text((50, 80 + number * 30), line, fontsize=14)
        document.save(INPUT / name)


def main():
    llm = OllamaClient()
    pipeline = RAGPipeline(VectorStore(Embedder()), llm)
    pipeline.add_document(create_sample())
    create_invoice("good_invoice.pdf", "30-12-2026")
    create_invoice("bad_invoice.pdf", "45-13-2026")

    chat = ChatSession(DocumentAgent(llm, AgentTools(pipeline)), llm)
    print("Ready. Files: sample_rules.pdf, good_invoice.pdf, bad_invoice.pdf")

    while question := input("\nYou (press Enter to stop): ").strip():
        try:
            answer = chat.ask(question)
        except LLMError as error:
            print(f"Error: {error}")
            continue
        if chat.searched_for != question:
            print(f"  Understood as: {chat.searched_for}")
        print(f"  Tool used: {answer.tool}\n\n{answer.text}")


if __name__ == "__main__":
    main()
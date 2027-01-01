import shutil
import tempfile
from functools import lru_cache
from pathlib import Path
from typing import Annotated

from fastapi import Depends, FastAPI, File, HTTPException, UploadFile
from pydantic import BaseModel, StringConstraints

from app.agent.document_agent import DocumentAgent
from app.agent.tools import AgentTools
from app.chat.chat_session import ChatSession
from app.extraction.document_extractor import DocumentExtractor
from app.rag.llm_client import LLMError, OllamaClient
from app.validation.invoice_validator import InvoiceValidator

MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB

app = FastAPI(title="AI PDF Intelligence")


class Services:
    """Everything the endpoints need, created only once."""

    def __init__(self, pipeline, llm, input_dir: str = "data/input"):
        self.pipeline = pipeline
        self.llm = llm
        self.input_dir = Path(input_dir)
        self.agent = DocumentAgent(llm, AgentTools(pipeline, input_dir))
        self.chats: dict[str, ChatSession] = {}

    def get_chat(self, session_id: str) -> ChatSession:
        # Each user has a separate conversation
        if session_id not in self.chats:
            self.chats[session_id] = ChatSession(self.agent, self.llm)
        return self.chats[session_id]


@lru_cache
def get_services() -> Services:
    # Imported here because loading the embedding model is slow
    from app.rag.embedder import Embedder
    from app.rag.rag_pipeline import RAGPipeline
    from app.rag.vector_store import VectorStore

    llm = OllamaClient()
    return Services(RAGPipeline(VectorStore(Embedder()), llm), llm)


Text = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1000)
]


class ChatRequest(BaseModel):
    question: Text
    session_id: Text


def save_upload(file: UploadFile, folder: str) -> Path:
    """Check an uploaded PDF and save it in a temporary folder."""
    # Keep only the file name, so a file cannot be saved somewhere else
    name = Path((file.filename or "").replace("\\", "/")).name
    if not name.lower().endswith(".pdf"):
        raise HTTPException(415, "Only PDF files are allowed")

    content = file.file.read(MAX_FILE_SIZE + 1)
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(413, "The file is larger than 10 MB")

    path = Path(folder) / name
    path.write_bytes(content)
    return path


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/documents", status_code=201)
def add_document(
    file: Annotated[UploadFile, File()],
    services: Annotated[Services, Depends(get_services)],
) -> dict:
    """Upload a PDF, so that questions can be asked about it."""
    with tempfile.TemporaryDirectory() as folder:
        path = save_upload(file, folder)
        try:
            chunks = services.pipeline.add_document(str(path))
        except ValueError as error:
            raise HTTPException(422, str(error)) from error

        # Keep the file only after it was read successfully
        services.input_dir.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, services.input_dir / path.name)

    return {"file_name": path.name, "chunks": chunks}


@app.post("/chat")
def chat(
    request: ChatRequest,
    services: Annotated[Services, Depends(get_services)],
) -> dict:
    """Ask the agent a question."""
    session = services.get_chat(request.session_id)
    try:
        answer = session.ask(request.question)
    except LLMError as error:
        raise HTTPException(503, str(error)) from error

    return {
        "answer": answer.text,
        "tool": answer.tool,
        "understood_as": session.searched_for,
    }


@app.post("/invoices/check")
def check_invoice(file: Annotated[UploadFile, File()]) -> dict:
    """Extract an invoice and report problems. The file is not kept."""
    with tempfile.TemporaryDirectory() as folder:
        path = save_upload(file, folder)
        try:
            result = DocumentExtractor().extract(str(path))
        except ValueError as error:
            raise HTTPException(422, str(error)) from error

    report = InvoiceValidator().validate(result)
    return {**result.to_dict(), "validation": report.to_dict()}
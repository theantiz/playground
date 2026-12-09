"""Pydantic request and response schemas for the RAG API."""

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: str
    api_key_configured: bool
    chat_model: str
    embedding_model: str
    vector_store: str
    document_count: int


class DocumentItem(BaseModel):
    doc_id: str
    filename: str
    chunk_count: int


class DocumentListResponse(BaseModel):
    documents: list[DocumentItem]


class UploadResponse(BaseModel):
    doc_id: str
    filename: str
    chunk_count: int
    message: str


class DeleteDocumentResponse(BaseModel):
    doc_id: str
    deleted_chunks: int
    message: str


class ChatRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=4000)
    top_k: int = Field(default=4, ge=1, le=12)


class SourceChunk(BaseModel):
    doc_id: str
    filename: str
    page: int | None = None
    snippet: str


class ChatResponse(BaseModel):
    answer: str
    sources: list[SourceChunk]

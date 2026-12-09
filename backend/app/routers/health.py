"""Health check endpoint."""

from fastapi import APIRouter, Depends

from app.dependencies import get_rag_service
from app.schemas import HealthResponse
from app.services.rag_service import RagService

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
def health_check(rag: RagService = Depends(get_rag_service)) -> HealthResponse:
    return HealthResponse(
        status="ok",
        api_key_configured=rag.api_key_configured,
        chat_model=rag.settings.gemini_chat_model,
        embedding_model=rag.settings.gemini_embedding_model,
        vector_store="chromadb",
        document_count=len(rag.list_documents()),
    )

"""RAG chat query endpoint."""

from fastapi import APIRouter, Depends

from app.dependencies import get_rag_service
from app.schemas import ChatRequest, ChatResponse
from app.services.rag_service import RagService

router = APIRouter(tags=["chat"])


@router.post("/chat", response_model=ChatResponse)
def chat(
    payload: ChatRequest,
    rag: RagService = Depends(get_rag_service),
) -> ChatResponse:
    return rag.answer_question(question=payload.question, top_k=payload.top_k)

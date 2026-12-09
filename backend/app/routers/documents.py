"""Document upload, listing, and deletion endpoints."""

from fastapi import APIRouter, Depends, File, UploadFile

from app.dependencies import get_rag_service
from app.schemas import DeleteDocumentResponse, DocumentListResponse, UploadResponse
from app.services.rag_service import RagService

router = APIRouter(prefix="/documents", tags=["documents"])


@router.get("", response_model=DocumentListResponse)
def list_documents(rag: RagService = Depends(get_rag_service)) -> DocumentListResponse:
    return DocumentListResponse(documents=rag.list_documents())


@router.post("/upload", response_model=UploadResponse)
async def upload_document(
    file: UploadFile = File(...),
    rag: RagService = Depends(get_rag_service),
) -> UploadResponse:
    content = await file.read()
    filename = file.filename or "document.txt"
    return rag.ingest_bytes(filename=filename, content=content)


@router.delete("/{doc_id}", response_model=DeleteDocumentResponse)
def delete_document(
    doc_id: str,
    rag: RagService = Depends(get_rag_service),
) -> DeleteDocumentResponse:
    deleted_chunks = rag.delete_document(doc_id)
    return DeleteDocumentResponse(
        doc_id=doc_id,
        deleted_chunks=deleted_chunks,
        message=f"Deleted {deleted_chunks} chunks for document '{doc_id}'.",
    )

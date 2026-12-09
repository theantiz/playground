"""RAG ingestion, vector store management, and Gemini retrieval service."""

from __future__ import annotations

import uuid
from collections import Counter
from pathlib import Path
from typing import Any

import chromadb
import docx
import pymupdf
from fastapi import HTTPException, status
from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_core.prompts import ChatPromptTemplate
from langchain_google_genai import ChatGoogleGenerativeAI, GoogleGenerativeAIEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.config import Settings
from app.schemas import ChatResponse, DocumentItem, SourceChunk, UploadResponse

SUPPORTED_EXTENSIONS = {".pdf", ".txt", ".md", ".docx"}

RAG_SYSTEM_PROMPT = """You are a helpful, accurate assistant answering questions strictly based on the provided document context.
If the context does not contain enough information to answer the question, state clearly what is missing rather than guessing.
Cite the source filenames when relevant."""


def _extract_text_content(content: Any) -> str:
    """Normalize LangChain AIMessage.content into plain text."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts: list[str] = []
        for item in content:
            if isinstance(item, str):
                parts.append(item)
            elif isinstance(item, dict) and item.get("type") == "text":
                parts.append(str(item.get("text", "")))
        return "\n".join(part for part in parts if part)
    return str(content)


def _load_pdf(file_path: Path, doc_id: str, filename: str) -> list[Document]:
    docs: list[Document] = []
    with pymupdf.open(str(file_path)) as pdf:
        for index, page in enumerate(pdf, start=1):
            text = page.get_text("text").strip()
            if text:
                docs.append(
                    Document(
                        page_content=text,
                        metadata={
                            "doc_id": doc_id,
                            "filename": filename,
                            "page": index,
                        },
                    )
                )
    return docs


def _load_docx(file_path: Path, doc_id: str, filename: str) -> list[Document]:
    document = docx.Document(str(file_path))
    paragraphs = [p.text.strip() for p in document.paragraphs if p.text.strip()]
    for table in document.tables:
        for row in table.rows:
            cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
            if cells:
                paragraphs.append(" | ".join(cells))
    text = "\n\n".join(paragraphs).strip()
    if not text:
        return []
    return [
        Document(
            page_content=text,
            metadata={"doc_id": doc_id, "filename": filename},
        )
    ]


def _load_plain_text(file_path: Path, doc_id: str, filename: str) -> list[Document]:
    text = file_path.read_text(encoding="utf-8", errors="replace").strip()
    if not text:
        return []
    return [
        Document(
            page_content=text,
            metadata={"doc_id": doc_id, "filename": filename},
        )
    ]


LOADERS = {
    ".pdf": _load_pdf,
    ".docx": _load_docx,
    ".txt": _load_plain_text,
    ".md": _load_plain_text,
}


class RagService:
    """Manages ChromaDB persistence, document chunking, and Gemini RAG queries."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.chroma_dir = settings.resolve_path(settings.chroma_persist_dir)
        self.upload_dir = settings.resolve_path(settings.upload_dir)
        self.chroma_dir.mkdir(parents=True, exist_ok=True)
        self.upload_dir.mkdir(parents=True, exist_ok=True)

        self._chroma_client = chromadb.PersistentClient(path=str(self.chroma_dir))
        self._splitter = RecursiveCharacterTextSplitter(
            chunk_size=settings.chunk_size,
            chunk_overlap=settings.chunk_overlap,
        )

    @property
    def api_key_configured(self) -> bool:
        return bool(self.settings.google_api_key.strip())

    def _require_api_key(self) -> str:
        key = self.settings.google_api_key.strip()
        if not key:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="GOOGLE_API_KEY is not configured. Add it to backend/.env and restart the server.",
            )
        return key

    def _get_collection(self) -> chromadb.Collection:
        return self._chroma_client.get_or_create_collection(
            name=self.settings.chroma_collection_name
        )

    def _get_embeddings(self) -> GoogleGenerativeAIEmbeddings:
        api_key = self._require_api_key()
        return GoogleGenerativeAIEmbeddings(
            model=self.settings.gemini_embedding_model,
            api_key=api_key,
        )

    def _get_vector_store(self) -> Chroma:
        return Chroma(
            client=self._chroma_client,
            collection_name=self.settings.chroma_collection_name,
            embedding_function=self._get_embeddings(),
        )

    def get_chunk_count(self) -> int:
        return self._get_collection().count()

    def list_documents(self) -> list[DocumentItem]:
        collection = self._get_collection()
        result = collection.get(include=["metadatas"])
        metadatas = result.get("metadatas") or []

        counts: Counter[tuple[str, str]] = Counter()
        for meta in metadatas:
            if not meta:
                continue
            doc_id = str(meta.get("doc_id", "unknown"))
            filename = str(meta.get("filename", "unknown"))
            counts[(doc_id, filename)] += 1

        return [
            DocumentItem(doc_id=doc_id, filename=filename, chunk_count=count)
            for (doc_id, filename), count in sorted(
                counts.items(), key=lambda item: item[0][1].lower()
            )
        ]

    def ingest_bytes(self, filename: str, content: bytes) -> UploadResponse:
        safe_name = Path(filename).name
        ext = Path(safe_name).suffix.lower()
        if ext not in SUPPORTED_EXTENSIONS:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported file type '{ext}'. Supported types: {', '.join(sorted(SUPPORTED_EXTENSIONS))}",
            )
        if not content:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Uploaded file is empty.",
            )

        self._require_api_key()

        doc_id = uuid.uuid4().hex[:12]
        stored_path = self.upload_dir / f"{doc_id}_{safe_name}"
        stored_path.write_bytes(content)

        try:
            docs = LOADERS[ext](stored_path, doc_id, safe_name)
            if not docs:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"No extractable text found in '{safe_name}'.",
                )

            chunks = self._splitter.split_documents(docs)
            if not chunks:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Could not split '{safe_name}' into text chunks.",
                )

            vector_store = self._get_vector_store()
            chunk_ids = [f"{doc_id}_{idx}" for idx in range(len(chunks))]
            vector_store.add_documents(documents=chunks, ids=chunk_ids)
        except HTTPException:
            stored_path.unlink(missing_ok=True)
            raise
        except Exception as exc:
            stored_path.unlink(missing_ok=True)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to index '{safe_name}': {exc}",
            ) from exc

        return UploadResponse(
            doc_id=doc_id,
            filename=safe_name,
            chunk_count=len(chunks),
            message=f"Indexed '{safe_name}' into {len(chunks)} chunks.",
        )

    def delete_document(self, doc_id: str) -> int:
        collection = self._get_collection()
        existing = collection.get(where={"doc_id": doc_id}, include=[])
        ids = existing.get("ids") or []
        if not ids:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Document '{doc_id}' not found.",
            )

        collection.delete(where={"doc_id": doc_id})
        for file_path in self.upload_dir.glob(f"{doc_id}_*"):
            file_path.unlink(missing_ok=True)
        return len(ids)

    def answer_question(self, question: str, top_k: int = 4) -> ChatResponse:
        api_key = self._require_api_key()
        if self.get_chunk_count() == 0:
            return ChatResponse(
                answer="No documents are indexed yet. Upload a PDF, TXT, MD, or DOCX file first.",
                sources=[],
            )

        vector_store = self._get_vector_store()
        retrieved = vector_store.similarity_search(question, k=top_k)
        if not retrieved:
            return ChatResponse(
                answer="No relevant passages were found in the indexed documents.",
                sources=[],
            )

        context_blocks: list[str] = []
        sources: list[SourceChunk] = []
        for idx, doc in enumerate(retrieved, start=1):
            meta = doc.metadata or {}
            filename = str(meta.get("filename", "unknown"))
            doc_id = str(meta.get("doc_id", "unknown"))
            raw_page = meta.get("page")
            page = int(raw_page) if raw_page is not None else None

            header = f"[Source {idx}: {filename}" + (
                f", page {page}]" if page is not None else "]"
            )
            context_blocks.append(f"{header}\n{doc.page_content}")

            snippet = doc.page_content.strip().replace("\n", " ")
            if len(snippet) > 280:
                snippet = f"{snippet[:277]}..."
            sources.append(
                SourceChunk(
                    doc_id=doc_id,
                    filename=filename,
                    page=page,
                    snippet=snippet,
                )
            )

        prompt = ChatPromptTemplate.from_messages(
            [
                ("system", RAG_SYSTEM_PROMPT),
                (
                    "human",
                    "Context:\n{context}\n\nQuestion:\n{question}",
                ),
            ]
        )
        llm = ChatGoogleGenerativeAI(
            model=self.settings.gemini_chat_model,
            api_key=api_key,
            temperature=0.2,
        )
        chain = prompt | llm
        response = chain.invoke(
            {
                "context": "\n\n---\n\n".join(context_blocks),
                "question": question,
            }
        )

        return ChatResponse(
            answer=_extract_text_content(response.content),
            sources=sources,
        )

"""API and RAG pipeline tests using an isolated temporary workspace."""

from __future__ import annotations

import io
from pathlib import Path
from unittest.mock import patch

import docx
import pymupdf
from fastapi.testclient import TestClient
from langchain_core.embeddings import Embeddings
from langchain_core.messages import AIMessage

from app.config import Settings
from app.dependencies import get_rag_service
from app.main import app
from app.services.rag_service import RagService


class DeterministicEmbeddings(Embeddings):
    """Lightweight offline embeddings for verifying ChromaDB indexing and retrieval."""

    def _embed(self, text: str) -> list[float]:
        lower = text.lower()
        return [
            float(lower.count("fastapi") + 1),
            float(lower.count("chroma") + 1),
            float(lower.count("gemini") + 1),
            float(len(lower) % 97 + 1),
        ]

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [self._embed(t) for t in texts]

    def embed_query(self, text: str) -> list[float]:
        return self._embed(text)


def _create_test_client(tmp_path: Path, api_key: str = "test-key") -> TestClient:
    settings = Settings(
        google_api_key=api_key,
        chroma_persist_dir=str(tmp_path / "chroma"),
        upload_dir=str(tmp_path / "uploads"),
    )
    service = RagService(settings)
    app.dependency_overrides[get_rag_service] = lambda: service
    return TestClient(app)


def test_health_without_api_key(tmp_path: Path) -> None:
    client = _create_test_client(tmp_path, api_key="")
    try:
        res = client.get("/api/health")
        assert res.status_code == 200
        body = res.json()
        assert body["status"] == "ok"
        assert body["api_key_configured"] is False
        assert body["vector_store"] == "chromadb"
        assert body["document_count"] == 0
    finally:
        app.dependency_overrides.clear()


def test_upload_requires_api_key(tmp_path: Path) -> None:
    client = _create_test_client(tmp_path, api_key="")
    try:
        res = client.post(
            "/api/documents/upload",
            files={"file": ("notes.txt", b"hello rag", "text/plain")},
        )
        assert res.status_code == 400
        assert "GOOGLE_API_KEY" in res.json()["detail"]
    finally:
        app.dependency_overrides.clear()


def test_ingest_list_chat_and_delete_roundtrip(tmp_path: Path) -> None:
    client = _create_test_client(tmp_path, api_key="fake-gemini-key")
    fake_embeddings = DeterministicEmbeddings()

    pdf_doc = pymupdf.open()
    page = pdf_doc.new_page()
    page.insert_text((72, 72), "FastAPI works smoothly with ChromaDB and Gemini.")
    pdf_bytes = pdf_doc.tobytes()
    pdf_doc.close()

    word_doc = docx.Document()
    word_doc.add_paragraph("Next.js renders Markdown answers from the RAG endpoint.")
    docx_buf = io.BytesIO()
    word_doc.save(docx_buf)

    try:
        with patch.object(
            RagService, "_get_embeddings", return_value=fake_embeddings
        ):
            # Upload TXT, PDF, and DOCX
            r1 = client.post(
                "/api/documents/upload",
                files={"file": ("guide.md", b"# Guide\nFastAPI RAG setup.", "text/markdown")},
            )
            assert r1.status_code == 200
            doc1_id = r1.json()["doc_id"]

            r2 = client.post(
                "/api/documents/upload",
                files={"file": ("architecture.pdf", pdf_bytes, "application/pdf")},
            )
            assert r2.status_code == 200
            assert r2.json()["chunk_count"] >= 1

            r3 = client.post(
                "/api/documents/upload",
                files={
                    "file": (
                        "frontend.docx",
                        docx_buf.getvalue(),
                        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                    )
                },
            )
            assert r3.status_code == 200

            listed = client.get("/api/documents")
            assert listed.status_code == 200
            filenames = [d["filename"] for d in listed.json()["documents"]]
            assert filenames == ["architecture.pdf", "frontend.docx", "guide.md"]

            with patch(
                "app.services.rag_service.ChatGoogleGenerativeAI.invoke",
                return_value=AIMessage(content="FastAPI uses ChromaDB and Gemini."),
            ):
                chat_res = client.post(
                    "/api/chat",
                    json={"question": "What does FastAPI use?", "top_k": 2},
                )
            assert chat_res.status_code == 200
            chat_data = chat_res.json()
            assert chat_data["answer"] == "FastAPI uses ChromaDB and Gemini."
            assert len(chat_data["sources"]) == 2

            del_res = client.delete(f"/api/documents/{doc1_id}")
            assert del_res.status_code == 200
            assert del_res.json()["deleted_chunks"] >= 1

            listed_after = client.get("/api/documents")
            names_after = [d["filename"] for d in listed_after.json()["documents"]]
            assert "guide.md" not in names_after
            assert len(names_after) == 2
    finally:
        app.dependency_overrides.clear()

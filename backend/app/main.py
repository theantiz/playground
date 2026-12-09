"""FastAPI application entrypoint for the RAG backend."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.routers import chat, documents, health

settings = get_settings()

app = FastAPI(
    title="Playground RAG API",
    version="0.1.0",
    description="Playground Retrieval-Augmented Generation backend with LangChain, ChromaDB, and Google Gemini.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router, prefix="/api")
app.include_router(documents.router, prefix="/api")
app.include_router(chat.router, prefix="/api")


@app.get("/")
def root() -> dict[str, str]:
    return {"message": "Playground RAG API is running. Visit /docs for OpenAPI docs."}

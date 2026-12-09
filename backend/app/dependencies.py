"""FastAPI dependency providers."""

from functools import lru_cache

from app.config import get_settings
from app.services.rag_service import RagService


@lru_cache
def get_rag_service() -> RagService:
    """Return a cached RagService bound to application settings."""
    return RagService(get_settings())

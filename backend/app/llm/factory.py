from functools import lru_cache

from app.core.config import get_settings
from app.llm.base import LLMClient
from app.llm.gemini import GeminiClient
from app.llm.mock import MockClient


@lru_cache
def get_llm() -> LLMClient:
    """Return the configured model client, falling back to the offline mock when no key is set."""
    settings = get_settings()
    provider = settings.llm_provider.lower()
    if provider == "auto":
        provider = "gemini" if settings.gemini_api_key else "mock"
    if provider == "gemini":
        if not settings.gemini_api_key:
            raise RuntimeError("LLM_PROVIDER is 'gemini' but GEMINI_API_KEY is empty")
        return GeminiClient(
            api_key=settings.gemini_api_key,
            model=settings.gemini_model,
            embedding_model=settings.gemini_embedding_model,
            embedding_dim=settings.embedding_dim,
        )
    if provider == "mock":
        return MockClient()
    raise RuntimeError(f"Unknown LLM_PROVIDER '{settings.llm_provider}' (use auto, gemini or mock)")

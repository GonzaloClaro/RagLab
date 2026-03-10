"""Dependency injection for FastAPI.

Wires providers based on configuration. Change .env to swap implementations.
"""

from functools import lru_cache

from app.config import settings
from app.providers.base import EmbeddingProvider, LLMProvider, VectorStoreProvider


@lru_cache()
def get_embedding_provider() -> EmbeddingProvider:
    """Get the configured embedding provider."""
    if settings.embedding_provider == "sentence-transformers":
        from app.providers.sentence_transformer_embeddings import SentenceTransformerEmbeddingProvider
        return SentenceTransformerEmbeddingProvider(model_name=settings.embedding_model)
    else:
        from app.providers.mock_embeddings import MockEmbeddingProvider
        return MockEmbeddingProvider(dimensions=128)


@lru_cache()
def get_llm_provider() -> LLMProvider:
    """Get the configured LLM provider."""
    if settings.llm_provider == "ollama":
        from app.providers.ollama_llm import OllamaLLMProvider
        return OllamaLLMProvider(
            base_url=settings.ollama_base_url,
            model=settings.llm_model,
        )
    else:
        from app.providers.mock_llm import MockLLMProvider
        return MockLLMProvider()


@lru_cache()
def get_vector_store() -> VectorStoreProvider:
    """Get the configured vector store provider."""
    if settings.vector_store_provider == "faiss":
        from app.providers.faiss_store import FAISSVectorStore
        provider = get_embedding_provider()
        return FAISSVectorStore(dimensions=provider.get_dimensions())
    else:
        from app.providers.faiss_store import FAISSVectorStore
        return FAISSVectorStore(dimensions=128)

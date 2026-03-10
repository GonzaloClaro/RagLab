"""Abstract base classes for pluggable RAG providers.

These abstractions enable swapping implementations without changing service code.
For v1: mock embeddings + mock LLM + FAISS store.
Future: sentence-transformers, Ollama, Chroma/Qdrant/LanceDB.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass

import numpy as np


@dataclass
class VectorSearchResult:
    """A single result from vector store search."""
    id: str
    score: float
    metadata: dict


class EmbeddingProvider(ABC):
    """Abstract embedding provider. Converts text to dense vectors."""

    @abstractmethod
    async def embed_texts(self, texts: list[str]) -> np.ndarray:
        """Embed a list of texts. Returns array of shape (n_texts, dimensions)."""
        ...

    @abstractmethod
    def get_dimensions(self) -> int:
        """Return the embedding dimensionality."""
        ...

    @abstractmethod
    def get_name(self) -> str:
        """Return provider name for display."""
        ...


class LLMProvider(ABC):
    """Abstract LLM provider for response generation."""

    @abstractmethod
    async def generate(self, prompt: str, max_tokens: int = 1024) -> str:
        """Generate text from a prompt."""
        ...

    @abstractmethod
    def get_name(self) -> str:
        """Return provider name for display."""
        ...

    @abstractmethod
    def is_available(self) -> bool:
        """Check if the provider is currently available."""
        ...


class VectorStoreProvider(ABC):
    """Abstract vector store for indexing and similarity search."""

    @abstractmethod
    async def add(
        self,
        ids: list[str],
        embeddings: np.ndarray,
        metadata_list: list[dict],
    ) -> None:
        """Add vectors with metadata to the store."""
        ...

    @abstractmethod
    async def search(
        self,
        query_embedding: np.ndarray,
        top_k: int = 5,
        filters: dict | None = None,
    ) -> list[VectorSearchResult]:
        """Search for similar vectors, optionally filtering by metadata."""
        ...

    @abstractmethod
    async def delete(self, ids: list[str]) -> None:
        """Remove vectors by ID."""
        ...

    @abstractmethod
    async def clear(self) -> None:
        """Remove all vectors."""
        ...

    @abstractmethod
    async def get_stats(self) -> dict:
        """Return store statistics (count, dimensions, etc.)."""
        ...

    @abstractmethod
    async def save(self, path: str) -> None:
        """Persist the store to disk."""
        ...

    @abstractmethod
    async def load(self, path: str) -> None:
        """Load the store from disk."""
        ...

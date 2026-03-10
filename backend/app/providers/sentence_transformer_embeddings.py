"""Sentence Transformers embedding provider for real semantic embeddings.

This provider uses pre-trained transformer models to generate high-quality
dense embeddings. Requires: pip install sentence-transformers torch

Educational note: Unlike TF-IDF (word-level matching), transformer-based
embeddings capture semantic meaning. "happy" and "joyful" will have similar
vectors even though they share no words.
"""

import numpy as np

from app.providers.base import EmbeddingProvider


class SentenceTransformerEmbeddingProvider(EmbeddingProvider):
    """Real semantic embeddings via sentence-transformers.

    Default model: all-MiniLM-L6-v2 (fast, 384 dimensions, good quality).
    Install: pip install sentence-transformers torch
    """

    def __init__(self, model_name: str = "all-MiniLM-L6-v2"):
        self._model_name = model_name
        self._model = None
        self._dimensions: int | None = None

    def _load_model(self):
        if self._model is None:
            try:
                from sentence_transformers import SentenceTransformer
                self._model = SentenceTransformer(self._model_name)
                self._dimensions = self._model.get_sentence_embedding_dimension()
            except ImportError:
                raise RuntimeError(
                    "sentence-transformers not installed. "
                    "Run: pip install sentence-transformers torch\n"
                    "Or switch to EMBEDDING_PROVIDER=mock in .env"
                )

    async def embed_texts(self, texts: list[str]) -> np.ndarray:
        self._load_model()
        embeddings = self._model.encode(texts, normalize_embeddings=True)
        return np.asarray(embeddings, dtype=np.float32)

    def get_dimensions(self) -> int:
        self._load_model()
        return self._dimensions

    def get_name(self) -> str:
        return f"SentenceTransformers ({self._model_name})"

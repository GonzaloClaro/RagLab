"""Mock embedding provider using TF-IDF vectors.

Educational note: TF-IDF (Term Frequency-Inverse Document Frequency) creates
sparse-ish vectors based on word importance. It's not as powerful as neural
embeddings but demonstrates the concept of converting text to vectors for
similarity search. In production, you'd use models like all-MiniLM-L6-v2.
"""

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.decomposition import TruncatedSVD

from app.providers.base import EmbeddingProvider


class MockEmbeddingProvider(EmbeddingProvider):
    """TF-IDF based embeddings reduced to fixed dimensions via SVD.

    This is fast, requires no GPU, and is great for educational purposes.
    The vectors capture word-level similarity but miss semantic nuance.
    """

    def __init__(self, dimensions: int = 128):
        self._dimensions = dimensions
        self._vectorizer = TfidfVectorizer(
            max_features=5000,
            stop_words="english",
            ngram_range=(1, 2),
        )
        self._svd = TruncatedSVD(n_components=dimensions, random_state=42)
        self._is_fitted = False
        self._corpus: list[str] = []

    async def embed_texts(self, texts: list[str]) -> np.ndarray:
        if not texts:
            return np.array([]).reshape(0, self._dimensions)

        # Add to corpus and refit (simple approach for educational use)
        self._corpus.extend(texts)

        if len(self._corpus) < 2:
            # Not enough data for TF-IDF, return random unit vectors
            vecs = np.random.randn(len(texts), self._dimensions)
            norms = np.linalg.norm(vecs, axis=1, keepdims=True)
            return vecs / np.maximum(norms, 1e-10)

        tfidf_matrix = self._vectorizer.fit_transform(self._corpus)

        # SVD needs n_components < min(n_samples, n_features)
        n_components = min(self._dimensions, tfidf_matrix.shape[0] - 1, tfidf_matrix.shape[1] - 1)
        if n_components < 1:
            n_components = 1

        self._svd = TruncatedSVD(n_components=n_components, random_state=42)
        reduced = self._svd.fit_transform(tfidf_matrix)

        # Pad to target dimensions if needed
        if reduced.shape[1] < self._dimensions:
            padding = np.zeros((reduced.shape[0], self._dimensions - reduced.shape[1]))
            reduced = np.hstack([reduced, padding])

        # Normalize to unit vectors
        norms = np.linalg.norm(reduced, axis=1, keepdims=True)
        reduced = reduced / np.maximum(norms, 1e-10)

        # Return only the vectors for the requested texts (last N)
        self._is_fitted = True
        return reduced[-len(texts):]

    def get_dimensions(self) -> int:
        return self._dimensions

    def get_name(self) -> str:
        return f"Mock (TF-IDF + SVD, {self._dimensions}d)"

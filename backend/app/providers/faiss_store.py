"""FAISS vector store provider for local similarity search.

FAISS (Facebook AI Similarity Search) is an industry-standard library for
efficient similarity search. It stores vectors in memory and supports
fast nearest-neighbor queries. For this educational app, we use a simple
flat index (exact search) which is perfect for small-to-medium datasets.
"""

import json
import os
from pathlib import Path

import faiss
import numpy as np

from app.providers.base import VectorStoreProvider, VectorSearchResult


class FAISSVectorStore(VectorStoreProvider):
    """FAISS-based vector store with metadata stored alongside."""

    def __init__(self, dimensions: int = 128):
        self._dimensions = dimensions
        self._index: faiss.IndexFlatIP | None = None  # Inner product (cosine on unit vecs)
        self._ids: list[str] = []
        self._metadata: list[dict] = []
        self._init_index()

    def _init_index(self):
        """Initialize a new FAISS index."""
        self._index = faiss.IndexFlatIP(self._dimensions)
        self._ids = []
        self._metadata = []

    async def add(
        self,
        ids: list[str],
        embeddings: np.ndarray,
        metadata_list: list[dict],
    ) -> None:
        if len(ids) == 0:
            return

        # Ensure correct shape and type
        embeddings = np.asarray(embeddings, dtype=np.float32)
        if embeddings.ndim == 1:
            embeddings = embeddings.reshape(1, -1)

        # Reinitialize index if dimensions changed
        if embeddings.shape[1] != self._dimensions:
            self._dimensions = embeddings.shape[1]
            old_ids = self._ids[:]
            old_meta = self._metadata[:]
            self._init_index()
            # We lose old data on dimension change (expected for educational use)

        self._index.add(embeddings)
        self._ids.extend(ids)
        self._metadata.extend(metadata_list)

    async def search(
        self,
        query_embedding: np.ndarray,
        top_k: int = 5,
        filters: dict | None = None,
    ) -> list[VectorSearchResult]:
        if self._index is None or self._index.ntotal == 0:
            return []

        query_embedding = np.asarray(query_embedding, dtype=np.float32)
        if query_embedding.ndim == 1:
            query_embedding = query_embedding.reshape(1, -1)

        # Search more than needed if we have filters (some results may be filtered out)
        search_k = min(top_k * 3 if filters else top_k, self._index.ntotal)
        scores, indices = self._index.search(query_embedding, search_k)

        results = []
        for score, idx in zip(scores[0], indices[0]):
            if idx < 0 or idx >= len(self._ids):
                continue

            metadata = self._metadata[idx]

            # Apply metadata filters
            if filters:
                skip = False
                for key, value in filters.items():
                    if isinstance(value, list):
                        if metadata.get(key) not in value:
                            skip = True
                            break
                    elif metadata.get(key) != value:
                        skip = True
                        break
                if skip:
                    continue

            results.append(VectorSearchResult(
                id=self._ids[idx],
                score=float(score),
                metadata=metadata,
            ))

            if len(results) >= top_k:
                break

        return results

    async def delete(self, ids: list[str]) -> None:
        # FAISS flat index doesn't support deletion efficiently
        # Rebuild without the deleted IDs
        if not ids:
            return

        ids_set = set(ids)
        keep_indices = [i for i, id_ in enumerate(self._ids) if id_ not in ids_set]

        if not keep_indices:
            self._init_index()
            return

        # Reconstruct vectors for kept items
        kept_vectors = np.array([
            self._index.reconstruct(i) for i in keep_indices
        ], dtype=np.float32)

        kept_ids = [self._ids[i] for i in keep_indices]
        kept_metadata = [self._metadata[i] for i in keep_indices]

        self._init_index()
        self._index.add(kept_vectors)
        self._ids = kept_ids
        self._metadata = kept_metadata

    async def clear(self) -> None:
        self._init_index()

    async def get_stats(self) -> dict:
        return {
            "total_vectors": self._index.ntotal if self._index else 0,
            "dimensions": self._dimensions,
            "index_type": "FlatIP (exact cosine search)",
        }

    async def save(self, path: str) -> None:
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        if self._index and self._index.ntotal > 0:
            faiss.write_index(self._index, f"{path}.faiss")
            with open(f"{path}.meta.json", "w") as f:
                json.dump({"ids": self._ids, "metadata": self._metadata}, f)

    async def load(self, path: str) -> None:
        faiss_path = f"{path}.faiss"
        meta_path = f"{path}.meta.json"
        if os.path.exists(faiss_path) and os.path.exists(meta_path):
            self._index = faiss.read_index(faiss_path)
            self._dimensions = self._index.d
            with open(meta_path) as f:
                data = json.load(f)
                self._ids = data["ids"]
                self._metadata = data["metadata"]

"""
Indexing Service
=================
Bridges chunks, embeddings, and the vector store.  This is where text chunks
become searchable vectors.

Educational Notes:
- **The indexing step** converts human-readable text chunks into dense numerical
  vectors (embeddings) and stores them in a vector database for fast similarity
  search.  This is the critical step that makes retrieval possible.

- **Why embeddings?**  Text similarity via string matching is brittle -- "dog"
  and "puppy" share no characters but are semantically similar.  Embedding
  models (like all-MiniLM-L6-v2 or OpenAI text-embedding-3) map text into a
  high-dimensional space where semantically similar texts are close together.

- **Vector stores** (FAISS, Chroma, Qdrant, Pinecone) are specialized databases
  optimized for nearest-neighbor search in high-dimensional spaces.  They use
  techniques like approximate nearest neighbors (ANN) to make search fast
  even with millions of vectors.

- **2D projections** (PCA, t-SNE, UMAP) reduce high-dimensional embeddings
  to 2 dimensions for visualization.  This lets you *see* how your chunks
  cluster and whether semantically similar chunks are indeed close together.
  PCA is fast and deterministic; t-SNE/UMAP capture more structure but are
  slower and non-deterministic.

- **Index state tracking** records which documents have been indexed, with
  what embedding provider and dimensions.  This is important for consistency:
  you can't mix embeddings from different models in the same index.
"""

from __future__ import annotations

import time
import uuid
from datetime import datetime, timezone
from typing import Any

import numpy as np
from sqlalchemy.orm import Session

from app.providers.base import EmbeddingProvider, VectorStoreProvider


class IndexingService:
    """
    Orchestrates the embedding and indexing of text chunks.

    Flow:
        Chunks (text + metadata)
          -> EmbeddingProvider.embed_texts()  -> dense vectors
          -> VectorStoreProvider.add()         -> searchable index

    The service also tracks index state in the database so we know
    which documents are indexed and can perform reindexing.
    """

    def __init__(
        self,
        embedding_provider: EmbeddingProvider,
        vector_store: VectorStoreProvider,
    ):
        """
        Parameters
        ----------
        embedding_provider : EmbeddingProvider
            The provider that converts text to embedding vectors
            (e.g., MockEmbeddingProvider or SentenceTransformerEmbeddingProvider).
        vector_store : VectorStoreProvider
            The provider that stores and searches vectors
            (e.g., FAISSVectorStore).
        """
        self.embedding_provider = embedding_provider
        self.vector_store = vector_store

    # ------------------------------------------------------------------ #
    # Public API
    # ------------------------------------------------------------------ #

    async def index_chunks(
        self,
        document_id: str,
        chunks: list[dict],
        db: Session,
    ) -> dict:
        """
        Index chunks: generate embeddings and store them in the vector DB.

        Steps:
        1. Extract text content from each chunk.
        2. Generate embeddings via the embedding provider.
        3. Build metadata dicts for each chunk (for filtered search later).
        4. Add vectors + metadata to the vector store.
        5. Save/update the index state in the relational database.

        Parameters
        ----------
        document_id : str
            The document these chunks belong to.
        chunks : list[dict]
            Chunk dicts, each with at minimum: ``id``, ``content``.
            Additional metadata fields (heading, section, tags, sensitivity)
            are stored alongside the vector for filtered retrieval.
        db : Session
            SQLAlchemy database session for persisting index state.

        Returns
        -------
        dict
            Indexing statistics: chunks_indexed, embedding_dimensions,
            embedding_provider name, and indexing_time_ms.
        """
        if not chunks:
            return {
                "document_id": document_id,
                "chunks_indexed": 0,
                "embedding_dimensions": 0,
                "embedding_provider": self.embedding_provider.get_name(),
                "indexing_time_ms": 0.0,
            }

        start_time = time.time()

        # ── Step 1: Prepare text inputs and IDs ──
        texts = [chunk["content"] for chunk in chunks]
        chunk_ids = [chunk["id"] for chunk in chunks]

        # ── Step 2: Generate embeddings ──
        # The embedding provider converts each text chunk into a dense
        # numerical vector.  The shape will be (n_chunks, dimensions).
        embeddings = await self.embedding_provider.embed_texts(texts)
        dimensions = embeddings.shape[1] if embeddings.ndim == 2 else 0

        # ── Step 3: Build metadata for the vector store ──
        # Each vector is stored with metadata so we can filter during search.
        # For example, filtering by document_id lets us search within a
        # specific document, and filtering by sensitivity enforces access control.
        metadata_list = []
        for chunk in chunks:
            metadata_list.append({
                "document_id": document_id,
                "chunk_index": chunk.get("chunk_index", 0),
                "content": chunk["content"],
                "heading": chunk.get("heading"),
                "section": chunk.get("section"),
                "page_number": chunk.get("page_number"),
                "sensitivity": chunk.get("sensitivity", "public"),
                "category": chunk.get("category"),
                "tags": chunk.get("tags", []),
            })

        # ── Step 4: Store in vector DB ──
        await self.vector_store.add(chunk_ids, embeddings, metadata_list)

        # ── Step 5: Persist index state ──
        elapsed_ms = (time.time() - start_time) * 1000
        await self._save_index_state(
            document_id=document_id,
            chunks_indexed=len(chunks),
            dimensions=dimensions,
            db=db,
        )

        return {
            "document_id": document_id,
            "chunks_indexed": len(chunks),
            "embedding_dimensions": dimensions,
            "embedding_provider": self.embedding_provider.get_name(),
            "indexing_time_ms": round(elapsed_ms, 2),
        }

    async def get_index_status(
        self,
        document_id: str,
        db: Session,
    ) -> dict:
        """
        Get the current index status for a document.

        Returns whether the document has been indexed, how many chunks
        are in the index, the embedding dimensions, and timestamps.

        Parameters
        ----------
        document_id : str
            The document to check.
        db : Session
            SQLAlchemy database session.

        Returns
        -------
        dict
            Index status with is_indexed flag and statistics.
        """
        from app.models.chunk import IndexState

        state = db.query(IndexState).filter(
            IndexState.document_id == document_id
        ).first()

        if not state:
            return {
                "document_id": document_id,
                "is_indexed": False,
                "chunks_indexed": 0,
                "embedding_dimensions": None,
                "embedding_provider": None,
                "created_at": None,
                "updated_at": None,
            }

        return {
            "document_id": document_id,
            "is_indexed": state.chunks_indexed > 0,
            "chunks_indexed": state.chunks_indexed,
            "embedding_dimensions": state.embedding_dimensions,
            "embedding_provider": state.embedding_provider,
            "created_at": state.created_at.isoformat() if state.created_at else None,
            "updated_at": state.updated_at.isoformat() if state.updated_at else None,
        }

    async def get_embeddings_2d(
        self,
        document_id: str,
        db: Session,
    ) -> dict:
        """
        Get 2D projections of chunk embeddings for visualization.

        Uses PCA (Principal Component Analysis) to reduce the high-dimensional
        embedding vectors to 2 dimensions.  The result is a list of points
        that can be plotted as a scatter chart to visualize how chunks cluster.

        Why PCA?
        - It's fast and deterministic (same input always gives same output).
        - It preserves the directions of maximum variance, so the major
          structure of the embedding space is visible.
        - For more detailed visualization, t-SNE or UMAP would capture
          non-linear structure, but they're slower and non-deterministic.

        Parameters
        ----------
        document_id : str
            The document whose embeddings to project.
        db : Session
            SQLAlchemy database session.

        Returns
        -------
        dict
            Contains ``points`` (list of {chunk_id, x, y, label, heading,
            sensitivity}) and ``total_chunks``.
        """
        from app.models.chunk import Chunk

        # Load chunks for this document from the database
        chunks = db.query(Chunk).filter(
            Chunk.document_id == document_id
        ).order_by(Chunk.chunk_index).all()

        if not chunks:
            return {"points": [], "total_chunks": 0}

        # Re-embed the chunk texts to get their vectors.
        # In a production system you'd store embeddings alongside chunks
        # to avoid recomputation, but for educational purposes re-embedding
        # keeps the architecture simpler.
        texts = [chunk.content for chunk in chunks]
        embeddings = await self.embedding_provider.embed_texts(texts)

        # ── PCA reduction to 2D ──
        # PCA finds the two directions in the embedding space that capture
        # the most variance, then projects all points onto those directions.
        from sklearn.decomposition import PCA

        n_samples = embeddings.shape[0]
        # PCA needs at least 2 samples and n_components <= min(n_samples, n_features)
        n_components = min(2, n_samples, embeddings.shape[1])

        if n_components < 2:
            # Not enough data for meaningful 2D projection -- return
            # trivial coordinates.
            points = []
            for i, chunk in enumerate(chunks):
                points.append({
                    "chunk_id": chunk.id,
                    "x": float(i),
                    "y": 0.0,
                    "label": f"Chunk {chunk.chunk_index}",
                    "heading": chunk.heading,
                    "sensitivity": chunk.sensitivity,
                })
            return {"points": points, "total_chunks": len(chunks)}

        pca = PCA(n_components=2)
        coords_2d = pca.fit_transform(embeddings)

        # Build the response with each point's coordinates and metadata
        points = []
        for i, chunk in enumerate(chunks):
            # Create a short label: heading or first N characters of content
            label = chunk.heading or chunk.content[:50].replace("\n", " ") + "..."

            points.append({
                "chunk_id": chunk.id,
                "x": round(float(coords_2d[i, 0]), 6),
                "y": round(float(coords_2d[i, 1]), 6),
                "label": label,
                "heading": chunk.heading,
                "sensitivity": chunk.sensitivity,
            })

        return {
            "points": points,
            "total_chunks": len(chunks),
            "explained_variance_ratio": [
                round(float(v), 4) for v in pca.explained_variance_ratio_
            ],
        }

    async def reindex(
        self,
        document_id: str,
        chunks: list[dict],
        db: Session,
    ) -> dict:
        """
        Clear existing index data and rebuild from scratch.

        This is useful when:
        - Chunking options have changed (different strategy or chunk_size).
        - The embedding provider has changed (different model or dimensions).
        - Metadata has been updated and needs to be re-stored in the vector DB.

        Steps:
        1. Find and delete all existing vectors for this document.
        2. Re-index the new chunks.

        Parameters
        ----------
        document_id : str
            The document to reindex.
        chunks : list[dict]
            The new set of chunks to index.
        db : Session
            SQLAlchemy database session.

        Returns
        -------
        dict
            Same as index_chunks, showing the new indexing stats.
        """
        # ── Step 1: Remove old vectors ──
        # Find all chunk IDs for this document in the database
        from app.models.chunk import Chunk

        old_chunks = db.query(Chunk.id).filter(
            Chunk.document_id == document_id
        ).all()
        old_ids = [c.id for c in old_chunks]

        if old_ids:
            await self.vector_store.delete(old_ids)

        # ── Step 2: Index new chunks ──
        return await self.index_chunks(document_id, chunks, db)

    # ------------------------------------------------------------------ #
    # Private helpers
    # ------------------------------------------------------------------ #

    async def _save_index_state(
        self,
        document_id: str,
        chunks_indexed: int,
        dimensions: int,
        db: Session,
    ) -> None:
        """
        Create or update the IndexState record for a document.

        The IndexState table tracks which documents have been indexed,
        with what settings, and when.  This enables the UI to show
        index status and supports reindexing decisions.
        """
        from app.models.chunk import IndexState

        state = db.query(IndexState).filter(
            IndexState.document_id == document_id
        ).first()

        now = datetime.now(timezone.utc)

        if state:
            # Update existing record
            state.chunks_indexed = chunks_indexed
            state.embedding_dimensions = dimensions
            state.embedding_provider = self.embedding_provider.get_name()
            state.updated_at = now
        else:
            # Create new record
            state = IndexState(
                id=str(uuid.uuid4()),
                document_id=document_id,
                chunks_indexed=chunks_indexed,
                embedding_dimensions=dimensions,
                embedding_provider=self.embedding_provider.get_name(),
                created_at=now,
                updated_at=now,
            )
            db.add(state)

        db.commit()

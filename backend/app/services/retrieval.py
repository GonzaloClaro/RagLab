"""
Retrieval Service
==================
Implements multiple retrieval strategies for finding relevant chunks given
a natural-language query.

Educational Notes:
- **Retrieval is the R in RAG.**  The quality of retrieved chunks directly
  determines the quality of the generated answer.  A perfect LLM cannot
  compensate for irrelevant context.

- **Strategy comparison:**

  | Strategy | How it works                       | Best for                        |
  |----------|------------------------------------|---------------------------------|
  | naive    | Pure vector similarity             | General semantic search         |
  | filtered | Vector similarity + metadata       | Scoped search (by section, etc) |
  | bm25     | Keyword matching (term frequency)  | Exact keyword/phrase lookup     |
  | hybrid   | Vector + BM25 combined             | Best of both worlds             |

- **BM25** (Best Matching 25) is a classic information retrieval scoring
  function based on term frequency, inverse document frequency, and document
  length normalization.  It excels at finding exact keyword matches that
  embedding models sometimes miss (e.g., proper nouns, technical terms).

- **Hybrid retrieval** combines the semantic understanding of embeddings
  with the keyword precision of BM25.  The ``alpha`` parameter controls the
  balance: alpha=1.0 is pure vector, alpha=0.0 is pure BM25, alpha=0.5 is
  equal weight.  Research shows hybrid retrieval often outperforms either
  approach alone.

- **Score normalization:**  Vector similarity scores (cosine) and BM25 scores
  are on completely different scales.  To combine them meaningfully, both
  are normalized to [0, 1] using min-max normalization within each result set.
"""

from __future__ import annotations

import math
import re
import time
from collections import Counter, defaultdict
from typing import Any

from sqlalchemy.orm import Session

from app.providers.base import EmbeddingProvider, VectorStoreProvider


class RetrievalService:
    """
    Searches indexed chunks using configurable retrieval strategies.

    Supported strategies:
    - "naive":    Pure vector similarity search via the embedding provider
                  and vector store.
    - "filtered": Vector similarity with metadata-based pre/post-filtering.
    - "bm25":     Classic keyword-based retrieval using BM25 scoring.
    - "hybrid":   Weighted combination of vector + BM25 scores.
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
            Used to embed the query text for vector similarity search.
        vector_store : VectorStoreProvider
            The vector database containing indexed chunk embeddings.
        """
        self.embedding_provider = embedding_provider
        self.vector_store = vector_store

        # BM25 cache: avoids rebuilding the BM25 index on every query
        # when searching the same document set repeatedly.
        # Key: frozenset of document_ids, Value: BM25Index instance.
        self._bm25_cache: dict[frozenset[str], _BM25Index] = {}

    # ------------------------------------------------------------------ #
    # Public API
    # ------------------------------------------------------------------ #

    async def search(
        self,
        query: str,
        document_ids: list[str] | None,
        strategy: str,
        top_k: int,
        metadata_filters: dict | None,
        sensitivity_filter: list[str] | None,
        hybrid_alpha: float,
        db: Session,
    ) -> dict:
        """
        Search for relevant chunks using the specified strategy.

        Parameters
        ----------
        query : str
            The natural-language search query.
        document_ids : list[str] | None
            Restrict search to these documents.  None means search all.
        strategy : str
            One of "naive", "filtered", "bm25", "hybrid".
        top_k : int
            Maximum number of results to return.
        metadata_filters : dict | None
            Key-value pairs for metadata filtering (e.g., {"section": "Introduction"}).
        sensitivity_filter : list[str] | None
            Allowed sensitivity levels (e.g., ["public", "internal"]).
            Chunks with other sensitivity levels are excluded.
        hybrid_alpha : float
            Weight for vector score in hybrid mode (0.0-1.0).
            BM25 weight = 1.0 - hybrid_alpha.
        db : Session
            SQLAlchemy database session for loading chunk data.

        Returns
        -------
        dict
            Contains ``results`` (list of SearchResult-like dicts),
            ``query``, ``strategy``, ``total_chunks_searched``,
            and ``search_time_ms``.
        """
        start_time = time.time()

        # Dispatch to the appropriate strategy implementation
        strategy_map = {
            "naive": self._search_naive,
            "filtered": self._search_filtered,
            "bm25": self._search_bm25,
            "hybrid": self._search_hybrid,
        }

        if strategy not in strategy_map:
            raise ValueError(
                f"Unknown retrieval strategy: '{strategy}'. "
                f"Supported: {', '.join(strategy_map.keys())}"
            )

        results, total_searched = await strategy_map[strategy](
            query=query,
            document_ids=document_ids,
            top_k=top_k,
            metadata_filters=metadata_filters,
            sensitivity_filter=sensitivity_filter,
            hybrid_alpha=hybrid_alpha,
            db=db,
        )

        elapsed_ms = (time.time() - start_time) * 1000

        return {
            "results": results,
            "query": query,
            "strategy": strategy,
            "total_chunks_searched": total_searched,
            "search_time_ms": round(elapsed_ms, 2),
        }

    # ------------------------------------------------------------------ #
    # Strategy: Naive (pure vector similarity)
    # ------------------------------------------------------------------ #

    async def _search_naive(
        self,
        query: str,
        document_ids: list[str] | None,
        top_k: int,
        metadata_filters: dict | None,
        sensitivity_filter: list[str] | None,
        hybrid_alpha: float,
        db: Session,
    ) -> tuple[list[dict], int]:
        """
        Simple vector similarity search without any filtering.

        How it works:
        1. Embed the query text using the same embedding provider used for indexing.
        2. Search the vector store for the top-K most similar vectors.
        3. Return the results with scores and metadata.

        This is the simplest and fastest strategy.  It works well when you
        trust the embedding model to capture relevance and don't need
        metadata-based narrowing.
        """
        # Build vector store filters for document scoping
        vs_filters = self._build_vector_filters(document_ids, sensitivity_filter)

        # Embed the query
        query_embedding = await self.embedding_provider.embed_texts([query])
        query_vec = query_embedding[0]

        # Search the vector store
        raw_results = await self.vector_store.search(
            query_embedding=query_vec,
            top_k=top_k,
            filters=vs_filters if vs_filters else None,
        )

        # Get total count for stats
        stats = await self.vector_store.get_stats()
        total_searched = stats.get("total_vectors", 0)

        # Format results
        results = self._format_results(raw_results, match_type="vector", db=db)
        return results, total_searched

    # ------------------------------------------------------------------ #
    # Strategy: Filtered (vector + metadata filters)
    # ------------------------------------------------------------------ #

    async def _search_filtered(
        self,
        query: str,
        document_ids: list[str] | None,
        top_k: int,
        metadata_filters: dict | None,
        sensitivity_filter: list[str] | None,
        hybrid_alpha: float,
        db: Session,
    ) -> tuple[list[dict], int]:
        """
        Vector similarity search with metadata-based filtering.

        This extends naive search by applying metadata filters:
        the vector store's built-in filter support handles document_id and
        sensitivity, while additional metadata_filters (section, category,
        tags, etc.) are applied as post-filters on the results.

        When to use:
        - When you want to restrict results to specific sections or categories.
        - When sensitivity-based access control is needed.
        """
        # Combine all filters for the vector store
        vs_filters = self._build_vector_filters(
            document_ids, sensitivity_filter, metadata_filters
        )

        # Embed and search
        query_embedding = await self.embedding_provider.embed_texts([query])
        query_vec = query_embedding[0]

        # Request more results than top_k to account for post-filtering losses
        search_k = top_k * 3 if metadata_filters else top_k

        raw_results = await self.vector_store.search(
            query_embedding=query_vec,
            top_k=search_k,
            filters=vs_filters if vs_filters else None,
        )

        # Apply additional metadata filters that the vector store may not support
        if metadata_filters:
            raw_results = self._apply_metadata_filters(raw_results, metadata_filters)

        # Trim to top_k
        raw_results = raw_results[:top_k]

        stats = await self.vector_store.get_stats()
        total_searched = stats.get("total_vectors", 0)

        results = self._format_results(raw_results, match_type="vector", db=db)
        return results, total_searched

    # ------------------------------------------------------------------ #
    # Strategy: BM25 (keyword-based)
    # ------------------------------------------------------------------ #

    async def _search_bm25(
        self,
        query: str,
        document_ids: list[str] | None,
        top_k: int,
        metadata_filters: dict | None,
        sensitivity_filter: list[str] | None,
        hybrid_alpha: float,
        db: Session,
    ) -> tuple[list[dict], int]:
        """
        Keyword-based retrieval using the BM25 scoring algorithm.

        How BM25 works (simplified):
        1. Tokenize the query into individual terms.
        2. For each document (chunk), compute a score based on:
           - TF: How often each query term appears in the chunk (diminishing returns).
           - IDF: How rare each query term is across all chunks (rare terms matter more).
           - DL: Document length normalization (longer docs don't get unfair advantage).
        3. Sum the per-term scores for the final chunk score.

        BM25 excels at exact keyword matching.  If the user searches for
        "PostgreSQL configuration", BM25 will find chunks containing exactly
        those words, even if the embedding model maps them to a broader
        "database setup" cluster.

        Limitation: BM25 is purely lexical -- it misses synonyms and paraphrases.
        "car" and "automobile" are treated as completely different terms.
        """
        # Load all chunks for the target documents from the database
        chunk_records = self._load_chunks_from_db(
            document_ids, sensitivity_filter, db
        )

        if not chunk_records:
            return [], 0

        # Build or retrieve cached BM25 index
        cache_key = frozenset(document_ids) if document_ids else frozenset(["__all__"])
        bm25_index = self._bm25_cache.get(cache_key)

        if bm25_index is None or len(bm25_index.documents) != len(chunk_records):
            # Build a new BM25 index from the chunk contents
            bm25_index = _BM25Index(
                documents=[r["content"] for r in chunk_records],
                doc_metadata=chunk_records,
            )
            self._bm25_cache[cache_key] = bm25_index

        # Search with BM25
        scored_results = bm25_index.search(query, top_k=top_k)

        # Apply metadata filters if provided
        if metadata_filters:
            scored_results = [
                r for r in scored_results
                if self._matches_metadata(r["metadata"], metadata_filters)
            ]

        # Format results
        results = []
        for item in scored_results[:top_k]:
            meta = item["metadata"]
            results.append({
                "chunk_id": meta.get("id", ""),
                "chunk_index": meta.get("chunk_index", 0),
                "content": meta.get("content", ""),
                "score": round(item["score"], 6),
                "document_id": meta.get("document_id", ""),
                "filename": meta.get("filename", ""),
                "heading": meta.get("heading"),
                "section": meta.get("section"),
                "sensitivity": meta.get("sensitivity", "public"),
                "match_type": "bm25",
            })

        return results, len(chunk_records)

    # ------------------------------------------------------------------ #
    # Strategy: Hybrid (vector + BM25)
    # ------------------------------------------------------------------ #

    async def _search_hybrid(
        self,
        query: str,
        document_ids: list[str] | None,
        top_k: int,
        metadata_filters: dict | None,
        sensitivity_filter: list[str] | None,
        hybrid_alpha: float,
        db: Session,
    ) -> tuple[list[dict], int]:
        """
        Combine vector similarity and BM25 scores for hybrid retrieval.

        How hybrid retrieval works:
        1. Run both vector search and BM25 search independently.
        2. Normalize both score sets to [0, 1] using min-max normalization.
        3. For chunks that appear in both result sets, combine scores:
              final_score = alpha * vector_score + (1 - alpha) * bm25_score
        4. For chunks in only one set, use that score weighted by its alpha.
        5. Sort by final_score and return top_k.

        The alpha parameter controls the balance:
        - alpha = 1.0:  pure vector (same as naive)
        - alpha = 0.0:  pure BM25
        - alpha = 0.5:  equal weight (good default)
        - alpha = 0.7:  favor semantic similarity (common in practice)

        Research consistently shows that hybrid retrieval outperforms either
        approach alone, especially on diverse query types.
        """
        # ── Run both searches in sequence ──
        # (In a production system you'd run these concurrently with asyncio.gather)
        vector_results, vector_total = await self._search_naive(
            query=query,
            document_ids=document_ids,
            top_k=top_k * 2,  # Get more candidates for merging
            metadata_filters=metadata_filters,
            sensitivity_filter=sensitivity_filter,
            hybrid_alpha=hybrid_alpha,
            db=db,
        )

        bm25_results, bm25_total = await self._search_bm25(
            query=query,
            document_ids=document_ids,
            top_k=top_k * 2,
            metadata_filters=metadata_filters,
            sensitivity_filter=sensitivity_filter,
            hybrid_alpha=hybrid_alpha,
            db=db,
        )

        # ── Normalize scores to [0, 1] ──
        vector_results = self._normalize_scores(vector_results)
        bm25_results = self._normalize_scores(bm25_results)

        # ── Merge results ──
        # Build a lookup of chunk_id -> scores from each source
        merged: dict[str, dict] = {}

        for r in vector_results:
            cid = r["chunk_id"]
            merged[cid] = {
                **r,
                "vector_score": r["score"],
                "bm25_score": 0.0,
            }

        for r in bm25_results:
            cid = r["chunk_id"]
            if cid in merged:
                merged[cid]["bm25_score"] = r["score"]
            else:
                merged[cid] = {
                    **r,
                    "vector_score": 0.0,
                    "bm25_score": r["score"],
                }

        # ── Compute combined scores ──
        for cid, data in merged.items():
            data["score"] = round(
                hybrid_alpha * data["vector_score"]
                + (1.0 - hybrid_alpha) * data["bm25_score"],
                6,
            )
            data["match_type"] = "hybrid"

        # ── Sort by combined score and return top_k ──
        sorted_results = sorted(
            merged.values(), key=lambda x: x["score"], reverse=True
        )[:top_k]

        # Clean up internal fields before returning
        results = []
        for r in sorted_results:
            results.append({
                "chunk_id": r["chunk_id"],
                "chunk_index": r.get("chunk_index", 0),
                "content": r["content"],
                "score": r["score"],
                "document_id": r["document_id"],
                "filename": r.get("filename", ""),
                "heading": r.get("heading"),
                "section": r.get("section"),
                "sensitivity": r.get("sensitivity", "public"),
                "match_type": "hybrid",
            })

        total_searched = max(vector_total, bm25_total)
        return results, total_searched

    # ------------------------------------------------------------------ #
    # Helper methods
    # ------------------------------------------------------------------ #

    def _build_vector_filters(
        self,
        document_ids: list[str] | None,
        sensitivity_filter: list[str] | None,
        metadata_filters: dict | None = None,
    ) -> dict | None:
        """
        Build a filter dict for the vector store's search method.

        The FAISS vector store supports simple key-value filtering on metadata.
        We translate document_ids and sensitivity constraints into this format.
        """
        filters: dict[str, Any] = {}

        if document_ids:
            filters["document_id"] = document_ids

        if sensitivity_filter:
            filters["sensitivity"] = sensitivity_filter

        # Pass through any additional metadata filters that the vector store
        # can handle (simple equality checks).
        if metadata_filters:
            for key, value in metadata_filters.items():
                if value is not None:
                    filters[key] = value

        return filters if filters else None

    def _apply_metadata_filters(
        self,
        results: list,
        metadata_filters: dict,
    ) -> list:
        """
        Post-filter vector search results by metadata criteria.

        This handles filters that the vector store couldn't apply natively
        (e.g., list intersection for tags, case-insensitive string matching).
        """
        filtered = []
        for result in results:
            if self._matches_metadata(result.metadata, metadata_filters):
                filtered.append(result)
        return filtered

    @staticmethod
    def _matches_metadata(metadata: dict, filters: dict) -> bool:
        """Check if a metadata dict matches all filter criteria."""
        for key, filter_value in filters.items():
            if filter_value is None:
                continue

            meta_value = metadata.get(key)

            if isinstance(filter_value, list):
                # List filter: metadata value must be in the filter list,
                # or if metadata value is also a list, check intersection.
                if isinstance(meta_value, list):
                    if not set(filter_value) & set(meta_value):
                        return False
                elif meta_value not in filter_value:
                    return False
            elif isinstance(filter_value, str):
                if str(meta_value).lower() != filter_value.lower():
                    return False
            else:
                if meta_value != filter_value:
                    return False

        return True

    def _format_results(
        self,
        raw_results: list,
        match_type: str,
        db: Session,
    ) -> list[dict]:
        """
        Convert VectorSearchResult objects into response dicts.

        Enriches each result with the document's filename by looking it up
        in the database.
        """
        from app.models.document import Document

        # Cache document filenames to avoid repeated queries
        filename_cache: dict[str, str] = {}

        results = []
        for r in raw_results:
            doc_id = r.metadata.get("document_id", "")

            # Look up filename if not cached
            if doc_id and doc_id not in filename_cache:
                doc = db.query(Document.filename).filter(
                    Document.id == doc_id
                ).first()
                filename_cache[doc_id] = doc.filename if doc else ""

            results.append({
                "chunk_id": r.id,
                "chunk_index": r.metadata.get("chunk_index", 0),
                "content": r.metadata.get("content", ""),
                "score": round(float(r.score), 6),
                "document_id": doc_id,
                "filename": filename_cache.get(doc_id, ""),
                "heading": r.metadata.get("heading"),
                "section": r.metadata.get("section"),
                "sensitivity": r.metadata.get("sensitivity", "public"),
                "match_type": match_type,
            })

        return results

    def _load_chunks_from_db(
        self,
        document_ids: list[str] | None,
        sensitivity_filter: list[str] | None,
        db: Session,
    ) -> list[dict]:
        """
        Load chunk records from the database for BM25 search.

        Returns a list of dicts with all the fields needed for BM25
        scoring and result formatting.
        """
        from app.models.chunk import Chunk
        from app.models.document import Document

        query = db.query(Chunk, Document.filename).join(
            Document, Chunk.document_id == Document.id
        )

        if document_ids:
            query = query.filter(Chunk.document_id.in_(document_ids))

        if sensitivity_filter:
            query = query.filter(Chunk.sensitivity.in_(sensitivity_filter))

        rows = query.all()

        return [
            {
                "id": chunk.id,
                "document_id": chunk.document_id,
                "chunk_index": chunk.chunk_index,
                "content": chunk.content,
                "heading": chunk.heading,
                "section": chunk.section,
                "sensitivity": chunk.sensitivity or "public",
                "category": chunk.category,
                "tags": chunk.tags or [],
                "filename": filename,
            }
            for chunk, filename in rows
        ]

    @staticmethod
    def _normalize_scores(results: list[dict]) -> list[dict]:
        """
        Normalize result scores to the [0, 1] range using min-max scaling.

        This is essential for hybrid retrieval: vector similarity scores
        (typically 0.0-1.0 for cosine) and BM25 scores (unbounded positive
        values) must be on the same scale before combining.

        If all scores are identical, they are all set to 1.0 (no differentiation).
        """
        if not results:
            return results

        scores = [r["score"] for r in results]
        min_score = min(scores)
        max_score = max(scores)
        score_range = max_score - min_score

        for r in results:
            if score_range > 0:
                r["score"] = (r["score"] - min_score) / score_range
            else:
                r["score"] = 1.0  # All scores equal -> normalize to 1.0

        return results


# ====================================================================== #
# BM25 Index (internal helper)
# ====================================================================== #

class _BM25Index:
    """
    A simple BM25 implementation for keyword-based retrieval.

    BM25 (Okapi BM25) is a bag-of-words ranking function that scores
    documents based on query term frequency, inverse document frequency,
    and document length.  It's the standard baseline in information
    retrieval and is used by search engines like Elasticsearch.

    The scoring formula for a query Q with terms q1..qn against document D:

        score(D, Q) = sum_i  IDF(qi) * (TF(qi, D) * (k1 + 1))
                                       / (TF(qi, D) + k1 * (1 - b + b * |D|/avgdl))

    Where:
    - TF(qi, D) = frequency of term qi in document D
    - IDF(qi)   = log((N - n(qi) + 0.5) / (n(qi) + 0.5) + 1)
    - N         = total number of documents
    - n(qi)     = number of documents containing term qi
    - |D|       = length of document D (in tokens)
    - avgdl     = average document length across the corpus
    - k1, b     = free parameters (typically k1=1.5, b=0.75)
    """

    def __init__(
        self,
        documents: list[str],
        doc_metadata: list[dict],
        k1: float = 1.5,
        b: float = 0.75,
    ):
        self.documents = documents
        self.doc_metadata = doc_metadata
        self.k1 = k1
        self.b = b

        # Tokenize all documents
        self._tokenized: list[list[str]] = [
            self._tokenize(doc) for doc in documents
        ]

        # Compute document lengths and average
        self._doc_lengths: list[int] = [len(tokens) for tokens in self._tokenized]
        self._avgdl: float = (
            sum(self._doc_lengths) / len(self._doc_lengths)
            if self._doc_lengths else 1.0
        )

        # Build document frequency (DF) index: term -> count of docs containing it
        self._df: Counter = Counter()
        for tokens in self._tokenized:
            unique_terms = set(tokens)
            for term in unique_terms:
                self._df[term] += 1

        self._n_docs = len(documents)

    def search(self, query: str, top_k: int = 5) -> list[dict]:
        """
        Score all documents against the query and return top_k results.

        Returns a list of dicts with ``score`` and ``metadata`` keys,
        sorted by score descending.
        """
        query_tokens = self._tokenize(query)

        if not query_tokens:
            return []

        scores: list[float] = []
        for i in range(self._n_docs):
            score = self._score_document(query_tokens, i)
            scores.append(score)

        # Sort by score descending and take top_k
        scored_docs = sorted(
            enumerate(scores), key=lambda x: x[1], reverse=True
        )

        results = []
        for idx, score in scored_docs[:top_k]:
            if score > 0:
                results.append({
                    "score": score,
                    "metadata": self.doc_metadata[idx],
                })

        return results

    def _score_document(self, query_tokens: list[str], doc_idx: int) -> float:
        """Compute the BM25 score for a single document against the query."""
        doc_tokens = self._tokenized[doc_idx]
        doc_len = self._doc_lengths[doc_idx]

        # Build term frequency map for this document
        tf: Counter = Counter(doc_tokens)

        score = 0.0
        for term in query_tokens:
            if term not in tf:
                continue

            # IDF component: how rare is this term across documents?
            df = self._df.get(term, 0)
            idf = math.log(
                (self._n_docs - df + 0.5) / (df + 0.5) + 1.0
            )

            # TF component: how frequent is this term in this document?
            term_freq = tf[term]
            tf_component = (term_freq * (self.k1 + 1)) / (
                term_freq + self.k1 * (1 - self.b + self.b * doc_len / self._avgdl)
            )

            score += idf * tf_component

        return score

    @staticmethod
    def _tokenize(text: str) -> list[str]:
        """
        Simple whitespace + punctuation tokenizer.

        Converts to lowercase and splits on non-alphanumeric characters.
        Filters out tokens shorter than 2 characters.

        A production system would use a proper tokenizer (e.g., from NLTK
        or spaCy) with stemming/lemmatization for better recall.
        """
        tokens = re.findall(r"\b\w+\b", text.lower())
        return [t for t in tokens if len(t) >= 2]

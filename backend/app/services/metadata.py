"""
Metadata Service
=================
Manages document and chunk metadata throughout the RAG pipeline.

Educational Notes:
- **Why metadata matters for RAG:**  Metadata enables *filtered retrieval* --
  instead of searching all chunks blindly, you can narrow results by section,
  category, sensitivity level, or custom tags.  This dramatically improves
  precision in large document collections.

- **Automatic vs. manual metadata:**
    * Automatic: extracted from the text itself (headings, page numbers, length,
      detected title, keyword tags).  Zero user effort.
    * Manual: user-provided annotations (category, sensitivity overrides,
      custom key-value pairs).  Higher quality but requires effort.

- **Sensitivity classification:**
    Uses keyword/regex rules to flag chunks that may contain PII or
    confidential information.  This is a *heuristic* approach -- production
    systems would use more sophisticated NLP or dedicated PII detection
    libraries (e.g., Presidio, spaCy NER).  The goal here is to demonstrate
    how sensitivity filtering integrates with the retrieval pipeline.

- **TF-IDF-like tag extraction:**
    We compute simple word frequencies (excluding stop words) and pick the
    top-N keywords as tags.  True TF-IDF would also weigh *inverse document
    frequency* across a corpus, but single-document frequency is a reasonable
    approximation for tagging individual chunks.
"""

from __future__ import annotations

import re
from collections import Counter
from typing import Any

from sqlalchemy.orm import Session


# ── Default sensitivity rules ──────────────────────────────────────────────
# These define patterns that flag chunks as potentially sensitive.
# Each rule category maps to a list of regex patterns.

DEFAULT_SENSITIVITY_RULES: dict[str, list[str]] = {
    "pii_email": [
        r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}",
    ],
    "pii_phone": [
        r"\b\d{3}[-.\s]?\d{3}[-.\s]?\d{4}\b",           # US format: 123-456-7890
        r"\b\(\d{3}\)\s?\d{3}[-.\s]?\d{4}\b",            # (123) 456-7890
        r"\b\+\d{1,3}[-.\s]?\d{6,14}\b",                 # International: +1-234567890
    ],
    "pii_ssn": [
        r"\b\d{3}-\d{2}-\d{4}\b",                        # SSN format: 123-45-6789
    ],
    "confidential_keywords": [
        r"\bpassword\b",
        r"\bsecret\b",
        r"\bconfidential\b",
        r"\bclassified\b",
        r"\btop\s+secret\b",
        r"\bprivate\s+key\b",
        r"\baccess\s+token\b",
        r"\bapi[_\s]?key\b",
    ],
    "internal_keywords": [
        r"\binternal\s+only\b",
        r"\bdo\s+not\s+distribute\b",
        r"\bnot\s+for\s+public\b",
        r"\brestricted\b",
        r"\bdraft\b",
        r"\bproprietary\b",
    ],
}

# Stop words excluded from tag generation (common English words that
# don't carry topical meaning).
STOP_WORDS: set[str] = {
    "the", "a", "an", "and", "or", "but", "in", "on", "at", "to", "for",
    "of", "with", "by", "from", "is", "are", "was", "were", "be", "been",
    "being", "have", "has", "had", "do", "does", "did", "will", "would",
    "could", "should", "may", "might", "shall", "this", "that", "these",
    "those", "it", "its", "not", "no", "can", "all", "each", "every",
    "both", "few", "more", "most", "other", "some", "such", "than",
    "too", "very", "just", "about", "above", "after", "again", "also",
    "any", "because", "before", "between", "during", "into", "only",
    "over", "same", "so", "then", "there", "through", "under", "until",
    "up", "what", "when", "where", "which", "while", "who", "whom", "why",
    "how", "if", "out", "new", "one", "two", "three", "like", "many",
    "well", "back", "even", "give", "our", "way", "your", "his", "her",
    "she", "he", "they", "them", "we", "us", "my", "me", "him",
}


class MetadataService:
    """
    Manages automatic extraction, manual updates, sensitivity classification,
    and filtering of chunk metadata.

    This service sits between chunking and indexing in the pipeline:
        Extraction -> Preprocessing -> Chunking -> **Metadata** -> Indexing

    The metadata it produces enriches each chunk with contextual information
    that enables filtered retrieval and sensitivity-aware access control.
    """

    # ------------------------------------------------------------------ #
    # Public API
    # ------------------------------------------------------------------ #

    async def extract_metadata(
        self,
        chunks: list[dict],
        document_info: dict,
        page_boundaries: list[int] | None = None,
    ) -> list[dict]:
        """
        Add automatic metadata to each chunk.

        This enriches the raw chunk dicts (from the ChunkingService) with:
        - heading:      the nearest heading above the chunk (if not already set)
        - section:      the section label the chunk belongs to
        - page_number:  which page the chunk starts on (PDF only, uses page_boundaries)
        - chunk_length: character count of the chunk content
        - title:        detected document title (first heading or first meaningful line)
        - tags:         top keywords extracted via word-frequency analysis

        Parameters
        ----------
        chunks : list[dict]
            Chunk dicts from ChunkingService, each containing at minimum
            ``content``, ``start_char``, ``end_char``.
        document_info : dict
            Information about the source document (filename, file_type, etc.).
        page_boundaries : list[int] | None
            Character offsets where each page starts (from PDF extraction).
            None or empty for non-PDF documents.

        Returns
        -------
        list[dict]
            The same chunks with metadata fields added/updated.
        """
        # Detect the document title once (used for all chunks)
        doc_title = self._detect_title(chunks)

        for chunk in chunks:
            content = chunk.get("content", "")

            # ── Page number assignment ──
            # For PDFs, determine which page each chunk starts on by comparing
            # the chunk's start_char against the page boundary offsets.
            if page_boundaries:
                chunk["page_number"] = self._find_page_number(
                    chunk.get("start_char", 0), page_boundaries
                )

            # ── Chunk length ──
            chunk["chunk_length"] = len(content)

            # ── Section detection ──
            # If the chunk doesn't already have a section, try to infer one
            # from the heading or from section markers in the content.
            if not chunk.get("section"):
                chunk["section"] = self._detect_section(content, chunk.get("heading"))

            # ── Tag generation ──
            # Extract top keywords from the chunk content using word frequency.
            # These tags help with metadata-based filtering and browsing.
            if not chunk.get("tags"):
                chunk["tags"] = self._extract_tags(content, top_n=5)

            # ── Attach document-level metadata ──
            if not chunk.get("custom_metadata"):
                chunk["custom_metadata"] = {}
            chunk["custom_metadata"]["doc_title"] = doc_title
            chunk["custom_metadata"]["source_filename"] = document_info.get("filename", "")

        return chunks

    async def update_chunk_metadata(
        self,
        chunk_id: str,
        updates: dict,
        db: Session,
    ) -> dict:
        """
        Update metadata for a single chunk in the database.

        Supports updating: heading, section, category, tags, sensitivity,
        and custom_metadata.  Only the fields present in ``updates`` are
        modified; others are left unchanged.

        Parameters
        ----------
        chunk_id : str
            The UUID of the chunk to update.
        updates : dict
            Key-value pairs of metadata fields to update.
        db : Session
            SQLAlchemy database session.

        Returns
        -------
        dict
            The updated chunk data as a dictionary, or an error dict if
            the chunk was not found.
        """
        from app.models.chunk import Chunk

        chunk = db.query(Chunk).filter(Chunk.id == chunk_id).first()
        if not chunk:
            return {"error": f"Chunk not found: {chunk_id}"}

        # Allowlist of updatable metadata fields to prevent arbitrary
        # column modifications.
        allowed_fields = {
            "heading", "section", "category", "tags",
            "sensitivity", "custom_metadata",
        }

        for field, value in updates.items():
            if field in allowed_fields and hasattr(chunk, field):
                setattr(chunk, field, value)

        db.commit()
        db.refresh(chunk)

        return {
            "id": chunk.id,
            "heading": chunk.heading,
            "section": chunk.section,
            "category": chunk.category,
            "tags": chunk.tags,
            "sensitivity": chunk.sensitivity,
            "custom_metadata": chunk.custom_metadata,
        }

    async def classify_sensitivity(
        self,
        chunks: list[dict],
        rules: dict | None = None,
    ) -> list[dict]:
        """
        Classify the sensitivity level of each chunk using keyword/regex rules.

        How it works:
        1. Compile all rule patterns into regexes.
        2. For each chunk, scan content against every pattern.
        3. Assign a sensitivity level based on which rules matched:
           - "confidential" if any confidential_keywords or PII patterns match
           - "internal"     if any internal_keywords match (but no confidential)
           - "public"       if nothing matches (default)

        Parameters
        ----------
        chunks : list[dict]
            Chunk dicts with at minimum a ``content`` field.
        rules : dict | None
            Custom sensitivity rules.  Keys are category names, values are
            lists of regex pattern strings.  If None, DEFAULT_SENSITIVITY_RULES
            are used.

        Returns
        -------
        list[dict]
            Chunks with ``sensitivity`` and ``sensitivity_triggers`` fields updated.

        Educational note:
            This approach is fast but limited.  Keyword rules catch obvious
            patterns (emails, SSNs, the word "confidential") but miss context.
            For example, "my password is strong" would trigger the rule even
            though no actual password is exposed.  Production systems use
            NER models (like spaCy or Microsoft Presidio) for higher accuracy.
        """
        active_rules = rules if rules else DEFAULT_SENSITIVITY_RULES

        # Pre-compile all patterns for efficiency
        compiled_rules: dict[str, list[re.Pattern]] = {}
        for category, patterns in active_rules.items():
            compiled_rules[category] = [
                re.compile(pattern, re.IGNORECASE)
                for pattern in patterns
            ]

        for chunk in chunks:
            content = chunk.get("content", "")
            triggers: list[str] = []

            # Check each rule category against the chunk content
            matched_categories: set[str] = set()
            for category, compiled_patterns in compiled_rules.items():
                for pattern in compiled_patterns:
                    if pattern.search(content):
                        matched_categories.add(category)
                        triggers.append(f"{category}: {pattern.pattern}")
                        break  # One match per category is enough

            # Determine overall sensitivity level based on matched categories.
            # Confidential trumps internal, which trumps public.
            if any(cat in matched_categories for cat in (
                "pii_email", "pii_phone", "pii_ssn", "confidential_keywords"
            )):
                chunk["sensitivity"] = "confidential"
            elif "internal_keywords" in matched_categories:
                chunk["sensitivity"] = "internal"
            else:
                chunk["sensitivity"] = "public"

            # Store which rules triggered for transparency/debugging
            chunk["sensitivity_triggers"] = triggers

        return chunks

    async def filter_chunks(
        self,
        chunks: list[dict],
        filters: dict,
    ) -> list[dict]:
        """
        Filter chunks by metadata criteria.

        Supports filtering on any metadata field.  For each filter key-value
        pair, the chunk's corresponding field must match.  Special handling:
        - List values (e.g., tags): the chunk's field must contain at least
          one of the filter values (intersection).
        - String values: exact match (case-insensitive).
        - None values in filters are skipped.

        Parameters
        ----------
        chunks : list[dict]
            Chunk dicts to filter.
        filters : dict
            Key-value pairs where keys are metadata field names and values
            are the required values.

        Returns
        -------
        list[dict]
            Only the chunks that match ALL filter criteria.

        Example:
            >>> filters = {"sensitivity": "public", "category": "introduction"}
            >>> filtered = await svc.filter_chunks(chunks, filters)
        """
        if not filters:
            return chunks

        result: list[dict] = []

        for chunk in chunks:
            matches = True

            for key, filter_value in filters.items():
                if filter_value is None:
                    continue

                chunk_value = chunk.get(key)

                # ── List-to-list comparison (e.g., tags) ──
                # If the filter value is a list, check for intersection with
                # the chunk's list-valued field.
                if isinstance(filter_value, list):
                    if not isinstance(chunk_value, list):
                        matches = False
                        break
                    # At least one of the filter values must be in the chunk's list
                    if not set(filter_value) & set(chunk_value):
                        matches = False
                        break

                # ── String comparison (case-insensitive) ──
                elif isinstance(filter_value, str):
                    chunk_str = str(chunk_value).lower() if chunk_value is not None else ""
                    if chunk_str != filter_value.lower():
                        matches = False
                        break

                # ── Numeric / other comparison (exact) ──
                else:
                    if chunk_value != filter_value:
                        matches = False
                        break

            if matches:
                result.append(chunk)

        return result

    # ------------------------------------------------------------------ #
    # Private helpers
    # ------------------------------------------------------------------ #

    def _detect_title(self, chunks: list[dict]) -> str:
        """
        Detect the document title from chunk contents.

        Strategy:
        1. Look for the first heading in the earliest chunks.
        2. If no heading found, use the first meaningful line (non-empty,
           reasonably short) from the first chunk as the title.

        This heuristic works well for structured documents.  For documents
        without clear titles, it falls back to the first line of text.
        """
        for chunk in chunks[:3]:  # Only check first few chunks
            heading = chunk.get("heading")
            if heading:
                return heading

        # Fallback: first meaningful line from the first chunk
        if chunks:
            content = chunks[0].get("content", "")
            for line in content.split("\n"):
                stripped = line.strip()
                # A title candidate: non-empty, not too long, not a list item
                if stripped and len(stripped) < 200 and not stripped.startswith("-"):
                    return stripped

        return "Untitled Document"

    def _find_page_number(self, start_char: int, page_boundaries: list[int]) -> int:
        """
        Determine which page a character offset belongs to.

        Uses binary search logic: the page number is the index of the last
        page boundary that is <= start_char.  Page numbers are 1-indexed
        for human-friendly display.

        Example:
            page_boundaries = [0, 500, 1200, 1800]
            start_char = 750  ->  page 2 (between boundary 500 and 1200)
        """
        page = 1
        for i, boundary in enumerate(page_boundaries):
            if boundary <= start_char:
                page = i + 1  # 1-indexed
            else:
                break
        return page

    def _detect_section(self, content: str, heading: str | None) -> str | None:
        """
        Detect the section label for a chunk.

        Priority:
        1. Use the chunk's heading if available.
        2. Look for [SECTION: ...] markers in the chunk content.
        3. Return None if no section is identifiable.
        """
        if heading:
            return heading

        # Look for section markers that the preprocessing stage may have inserted
        section_match = re.search(r"\[SECTION:\s*([^\]]+)\]", content)
        if section_match:
            return section_match.group(1).strip()

        return None

    def _extract_tags(self, content: str, top_n: int = 5) -> list[str]:
        """
        Extract top-N keywords from chunk content using word frequency.

        Algorithm:
        1. Tokenize: split into lowercase words, remove short words (< 3 chars).
        2. Filter: remove stop words and purely numeric tokens.
        3. Count: tally word frequencies.
        4. Rank: return the top-N most frequent words as tags.

        This is a simplified TF (term frequency) approach.  In a full TF-IDF
        implementation, we'd also divide by how common each word is across
        all chunks (IDF), which would down-weight words like "document" that
        appear everywhere.  For single-chunk tagging, plain TF works well.
        """
        # Tokenize to lowercase words
        words = re.findall(r"\b[a-zA-Z]+\b", content.lower())

        # Filter out stop words, short words, and purely numeric tokens
        meaningful_words = [
            w for w in words
            if len(w) >= 3 and w not in STOP_WORDS
        ]

        if not meaningful_words:
            return []

        # Count frequencies and return top-N
        counter = Counter(meaningful_words)
        return [word for word, _ in counter.most_common(top_n)]

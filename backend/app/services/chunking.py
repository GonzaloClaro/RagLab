"""
Chunking Service
=================
Splits preprocessed text into overlapping or non-overlapping chunks using one
of several strategies.  This is the most critical service in the RAG pipeline
because chunk quality directly determines retrieval relevance.

Educational Notes:
- **Why chunk at all?**  Embedding models have a maximum input length (typically
  512 tokens for BERT-style models, up to 8192 for newer models).  Even when the
  model can handle long inputs, shorter, focused chunks yield more precise
  similarity matches during retrieval.

- **Trade-offs:**
    * Smaller chunks -> higher precision but risk losing context.
    * Larger chunks  -> more context but lower precision and higher cost.
    * Overlap        -> reduces the chance that a relevant passage is split
                        across a boundary, at the cost of more chunks.

Strategy Guide:
- **fixed_size**: Simplest approach.  Works well as a baseline.  Good for
  homogeneous text (e.g., plain prose without structure).
- **paragraph**: Respects natural paragraph boundaries.  Great for well-structured
  documents where each paragraph is a self-contained idea.
- **heading**: Uses document headings to define chunk boundaries.  Ideal for
  structured documents (manuals, reports, textbooks).
- **semantic**: Most sophisticated.  Detects topic shifts within the text using
  vocabulary-overlap heuristics.  Best when there are no headings and paragraphs
  vary widely in length.  NOTE: this is an *approximation* of true semantic
  chunking (which would use an embedding model); it uses Jaccard similarity
  of word sets between consecutive sentences as a lightweight proxy.
"""

from __future__ import annotations

import math
import re
import statistics
from typing import Any


class ChunkingService:
    """
    Splits text into chunks using a configurable strategy.

    Chunking options (passed as a dict):
        - strategy:          One of "fixed_size", "paragraph", "heading", "semantic".
        - chunk_size:        Target maximum chunk size (default 500).
        - overlap:           Number of characters (or units) of overlap between chunks (default 50).
        - separators:        Custom separator patterns for splitting (optional).
        - preserve_headings: If True, prepend the nearest heading to each chunk.
        - size_unit:         "characters" (default) or "words".
    """

    # Default configuration
    DEFAULT_CHUNK_SIZE: int = 500
    DEFAULT_OVERLAP: int = 50

    # ------------------------------------------------------------------ #
    # Public API
    # ------------------------------------------------------------------ #

    async def chunk(
        self,
        text: str,
        options: dict[str, Any],
    ) -> dict[str, Any]:
        """
        Split *text* into chunks according to the selected strategy.

        Parameters
        ----------
        text : str
            The preprocessed source text.
        options : dict
            Chunking options (see class docstring).

        Returns
        -------
        dict with keys:
            chunks      – List of chunk dicts, each containing:
                            content, start_char, end_char, chunk_index,
                            chunk_length, heading.
            stats       – Aggregate statistics about the resulting chunks.
            options_used– Echo of the resolved options.
        """
        strategy: str = options.get("strategy", "fixed_size")
        chunk_size: int = options.get("chunk_size", self.DEFAULT_CHUNK_SIZE)
        overlap: int = options.get("overlap", self.DEFAULT_OVERLAP)
        preserve_headings: bool = options.get("preserve_headings", False)
        size_unit: str = options.get("size_unit", "characters")

        # Dispatch to strategy implementation
        strategy_map = {
            "fixed_size": self._chunk_fixed_size,
            "paragraph": self._chunk_paragraph,
            "heading": self._chunk_heading,
            "semantic": self._chunk_semantic,
        }

        if strategy not in strategy_map:
            raise ValueError(
                f"Unknown chunking strategy: '{strategy}'. "
                f"Supported: {', '.join(strategy_map.keys())}"
            )

        raw_chunks: list[dict[str, Any]] = strategy_map[strategy](
            text=text,
            chunk_size=chunk_size,
            overlap=overlap,
            options=options,
            size_unit=size_unit,
        )

        # Optionally prepend headings to chunks that don't already have one
        if preserve_headings:
            raw_chunks = self._prepend_headings(text, raw_chunks)

        # Assign sequential indices
        for i, chunk in enumerate(raw_chunks):
            chunk["chunk_index"] = i

        stats = self._compute_stats(raw_chunks)

        resolved_options = {
            "strategy": strategy,
            "chunk_size": chunk_size,
            "overlap": overlap,
            "preserve_headings": preserve_headings,
            "size_unit": size_unit,
        }

        return {
            "chunks": raw_chunks,
            "stats": stats,
            "options_used": resolved_options,
        }

    # ------------------------------------------------------------------ #
    # Strategy: Fixed Size
    # ------------------------------------------------------------------ #

    def _chunk_fixed_size(
        self,
        text: str,
        chunk_size: int,
        overlap: int,
        options: dict[str, Any],
        size_unit: str,
    ) -> list[dict[str, Any]]:
        """
        Split text into fixed-size windows with optional overlap.

        How it works:
        1. Walk through the text in steps of (chunk_size - overlap).
        2. Each chunk is exactly *chunk_size* units long (except possibly the last).
        3. Overlap creates redundancy at boundaries so no sentence is lost.

        When to use:
        - As a baseline or when the document has no clear structure.
        - When you want predictable, uniform chunk sizes for your vector store.
        """
        chunks: list[dict[str, Any]] = []
        step = max(chunk_size - overlap, 1)

        if size_unit == "words":
            # Word-based chunking: split into words, chunk by word count,
            # then map back to character offsets.
            words = self._split_into_words_with_offsets(text)
            i = 0
            while i < len(words):
                end_idx = min(i + chunk_size, len(words))
                chunk_words = words[i:end_idx]
                if not chunk_words:
                    break

                start_char = chunk_words[0]["start"]
                end_char = chunk_words[-1]["end"]
                content = text[start_char:end_char]

                chunks.append(self._make_chunk(content, start_char, end_char))

                i += max(chunk_size - overlap, 1)
        else:
            # Character-based chunking
            i = 0
            while i < len(text):
                end = min(i + chunk_size, len(text))
                content = text[i:end]

                chunks.append(self._make_chunk(content, i, end))

                i += step
                # Avoid creating a tiny trailing chunk that's just overlap
                if i < len(text) and len(text) - i < overlap:
                    # Extend last chunk to end of text
                    content = text[chunks[-1]["start_char"] :]
                    chunks[-1]["content"] = content
                    chunks[-1]["end_char"] = len(text)
                    chunks[-1]["chunk_length"] = len(content)
                    break

        return chunks

    # ------------------------------------------------------------------ #
    # Strategy: Paragraph
    # ------------------------------------------------------------------ #

    def _chunk_paragraph(
        self,
        text: str,
        chunk_size: int,
        overlap: int,
        options: dict[str, Any],
        size_unit: str,
    ) -> list[dict[str, Any]]:
        """
        Split text on double-newline boundaries (paragraph breaks), merging
        small paragraphs together up to *chunk_size*.

        How it works:
        1. Split the text on ``\\n\\n`` to get natural paragraphs.
        2. Greedily accumulate paragraphs into a chunk until adding the next
           paragraph would exceed *chunk_size*.
        3. Start a new chunk, optionally including the last *overlap* characters
           from the previous chunk.

        When to use:
        - Documents with well-defined paragraphs (articles, reports).
        - When preserving paragraph integrity is important for retrieval quality.
        """
        # Split into paragraphs, keeping track of their positions in the source text
        para_splits = self._split_with_offsets(text, r"\n\n+")

        chunks: list[dict[str, Any]] = []
        current_paras: list[dict[str, Any]] = []
        current_size = 0

        for para in para_splits:
            para_len = self._measure(para["text"], size_unit)

            # If a single paragraph exceeds chunk_size, it becomes its own chunk
            if para_len > chunk_size and not current_paras:
                chunks.append(
                    self._make_chunk(para["text"], para["start"], para["end"])
                )
                continue

            # Would adding this paragraph exceed the limit?
            # Account for the separator between paragraphs
            separator_cost = 2 if current_paras else 0  # "\n\n" = 2 chars
            if current_size + separator_cost + para_len > chunk_size and current_paras:
                # Flush current accumulator as a chunk
                chunk_text, start, end = self._merge_paras(current_paras)
                chunks.append(self._make_chunk(chunk_text, start, end))

                # Handle overlap: carry over the last paragraph(s)
                current_paras, current_size = self._carry_overlap_paras(
                    current_paras, overlap, size_unit
                )

            current_paras.append(para)
            current_size = self._measure(
                "\n\n".join(p["text"] for p in current_paras), size_unit
            )

        # Flush remaining
        if current_paras:
            chunk_text, start, end = self._merge_paras(current_paras)
            chunks.append(self._make_chunk(chunk_text, start, end))

        return chunks

    # ------------------------------------------------------------------ #
    # Strategy: Heading
    # ------------------------------------------------------------------ #

    def _chunk_heading(
        self,
        text: str,
        chunk_size: int,
        overlap: int,
        options: dict[str, Any],
        size_unit: str,
    ) -> list[dict[str, Any]]:
        """
        Split text at heading boundaries (lines starting with ``#`` or ``[SECTION:``).

        How it works:
        1. Scan lines for heading patterns.
        2. Each heading starts a new section; the section runs until the next heading.
        3. If a section exceeds *chunk_size*, it is sub-chunked using fixed_size.
        4. The heading text is stored in the chunk metadata.

        When to use:
        - Structured documents with clear headings (textbooks, manuals, specs).
        - When you want each chunk to correspond to a logical section.
        """
        heading_pattern = re.compile(
            r"^(#{1,6}\s+.+|"          # Markdown headings
            r"\[SECTION:\s*[^\]]+\]|"   # Section markers from preprocessing
            r"\[HEADING\]\s*.+)$",      # Heading tags from extraction
            re.MULTILINE,
        )

        # Find all heading positions
        headings: list[dict[str, Any]] = []
        for match in heading_pattern.finditer(text):
            headings.append({
                "text": match.group(0).strip(),
                "start": match.start(),
            })

        if not headings:
            # No headings found: fall back to paragraph chunking
            return self._chunk_paragraph(text, chunk_size, overlap, options, size_unit)

        # Build sections between headings
        sections: list[dict[str, Any]] = []
        for i, heading in enumerate(headings):
            section_start = heading["start"]
            section_end = headings[i + 1]["start"] if i + 1 < len(headings) else len(text)
            section_text = text[section_start:section_end].rstrip()

            # Extract a clean heading title for metadata
            title = self._extract_heading_title(heading["text"])

            sections.append({
                "text": section_text,
                "start": section_start,
                "end": section_start + len(section_text),
                "heading": title,
            })

        # Handle any text *before* the first heading
        if headings[0]["start"] > 0:
            preamble_text = text[: headings[0]["start"]].rstrip()
            if preamble_text.strip():
                sections.insert(0, {
                    "text": preamble_text,
                    "start": 0,
                    "end": len(preamble_text),
                    "heading": None,
                })

        # Convert sections to chunks, sub-chunking oversized sections
        chunks: list[dict[str, Any]] = []
        for section in sections:
            section_size = self._measure(section["text"], size_unit)
            if section_size <= chunk_size:
                chunk = self._make_chunk(
                    section["text"], section["start"], section["end"]
                )
                chunk["heading"] = section.get("heading")
                chunks.append(chunk)
            else:
                # Sub-chunk this section using fixed_size strategy
                sub_chunks = self._chunk_fixed_size(
                    text=section["text"],
                    chunk_size=chunk_size,
                    overlap=overlap,
                    options=options,
                    size_unit=size_unit,
                )
                # Adjust offsets to be relative to the full source text
                for sc in sub_chunks:
                    sc["start_char"] += section["start"]
                    sc["end_char"] += section["start"]
                    sc["heading"] = section.get("heading")
                chunks.extend(sub_chunks)

        return chunks

    # ------------------------------------------------------------------ #
    # Strategy: Semantic (Approximate)
    # ------------------------------------------------------------------ #

    def _chunk_semantic(
        self,
        text: str,
        chunk_size: int,
        overlap: int,
        options: dict[str, Any],
        size_unit: str,
    ) -> list[dict[str, Any]]:
        """
        Approximate semantic chunking based on vocabulary shift between sentences.

        How it works:
        1. Split text into sentences.
        2. For each pair of consecutive sentences, compute Jaccard similarity
           of their word sets (a lightweight proxy for topical similarity).
        3. When similarity drops below a threshold, insert a chunk boundary.
        4. Merge consecutive "similar" sentences into chunks, respecting chunk_size.

        Why Jaccard similarity?
        - True semantic chunking uses an embedding model to compare sentence
          meanings.  Jaccard similarity of word sets is a much cheaper heuristic
          that still captures topic shifts (e.g., when vocabulary changes
          dramatically, we're likely discussing a new topic).

        When to use:
        - Unstructured text without headings or clear paragraphs.
        - When topic boundaries matter more than structural boundaries.
        - As a better-than-fixed-size approach when you can't use embeddings.

        Limitations:
        - Jaccard similarity is purely lexical; it misses synonyms and
          paraphrases.  For production RAG, consider using an embedding model
          for sentence similarity instead.
        """
        sentences = self._split_into_sentences(text)

        if not sentences:
            return []

        if len(sentences) == 1:
            return [self._make_chunk(text, 0, len(text))]

        # Compute pairwise Jaccard similarity between consecutive sentences
        similarities: list[float] = []
        for i in range(len(sentences) - 1):
            sim = self._jaccard_similarity(
                sentences[i]["text"], sentences[i + 1]["text"]
            )
            similarities.append(sim)

        # Determine split threshold: use a dynamic threshold based on the
        # distribution of similarities.  Split where similarity is notably
        # lower than average (below mean - 1 std, with a floor).
        if similarities:
            mean_sim = statistics.mean(similarities)
            std_sim = statistics.stdev(similarities) if len(similarities) > 1 else 0.0
            threshold = max(mean_sim - std_sim, 0.1)
        else:
            threshold = 0.1

        # Group sentences into chunks
        chunks: list[dict[str, Any]] = []
        current_group: list[dict[str, Any]] = [sentences[0]]
        current_size = self._measure(sentences[0]["text"], size_unit)

        for i in range(1, len(sentences)):
            sent = sentences[i]
            sent_size = self._measure(sent["text"], size_unit)
            sim = similarities[i - 1]

            # Start a new chunk if:
            # 1. Topic shift detected (low similarity), OR
            # 2. Adding this sentence would exceed chunk_size
            should_split = (
                sim < threshold
                or current_size + sent_size > chunk_size
            )

            if should_split and current_group:
                # Flush the current group as a chunk
                chunk_text, start, end = self._merge_sentences(current_group, text)
                chunks.append(self._make_chunk(chunk_text, start, end))

                # Handle overlap: include the last sentence(s) of the previous
                # chunk in the new one for context continuity.
                current_group, current_size = self._carry_overlap_sentences(
                    current_group, overlap, size_unit
                )

            current_group.append(sent)
            current_size = sum(
                self._measure(s["text"], size_unit) for s in current_group
            )

        # Flush remaining
        if current_group:
            chunk_text, start, end = self._merge_sentences(current_group, text)
            chunks.append(self._make_chunk(chunk_text, start, end))

        return chunks

    # ------------------------------------------------------------------ #
    # Sentence splitting
    # ------------------------------------------------------------------ #

    def _split_into_sentences(
        self, text: str
    ) -> list[dict[str, Any]]:
        """
        Split text into sentences with their character offsets.

        Uses a regex that splits on sentence-ending punctuation followed by
        whitespace, while handling common abbreviations (Mr., Dr., etc.).
        """
        # A pragmatic sentence-boundary regex.
        # It splits after . ! ? followed by whitespace and an uppercase letter,
        # but avoids splitting on common abbreviations.
        abbreviations = r"(?<!\bMr)(?<!\bMrs)(?<!\bDr)(?<!\bMs)(?<!\bProf)(?<!\bSt)(?<!\bvs)(?<!\be\.g)(?<!\bi\.e)"
        sentence_end = re.compile(
            abbreviations + r"([.!?])\s+(?=[A-Z\[\(])",
        )

        sentences: list[dict[str, Any]] = []
        last_end = 0

        for match in sentence_end.finditer(text):
            # The split point is right after the punctuation
            split_pos = match.end() - len(match.group(0)) + len(match.group(1)) + 1
            # Adjust: include the punctuation, split before the space
            end_pos = match.start() + 1 + len(match.group(1))
            sent_text = text[last_end:end_pos].strip()
            if sent_text:
                sentences.append({
                    "text": sent_text,
                    "start": last_end,
                    "end": end_pos,
                })
            last_end = end_pos

        # Capture any trailing text
        remaining = text[last_end:].strip()
        if remaining:
            sentences.append({
                "text": remaining,
                "start": last_end,
                "end": len(text),
            })

        return sentences

    # ------------------------------------------------------------------ #
    # Similarity computation
    # ------------------------------------------------------------------ #

    @staticmethod
    def _jaccard_similarity(text_a: str, text_b: str) -> float:
        """
        Compute Jaccard similarity between two texts based on their word sets.

        Jaccard(A, B) = |A intersection B| / |A union B|

        Returns a value between 0.0 (completely different vocabularies) and
        1.0 (identical word sets).  Stop words and short words (<3 chars) are
        excluded to focus on content-bearing terms.
        """
        # Simple stop-word list for English (kept minimal for performance)
        stop_words = {
            "the", "a", "an", "and", "or", "but", "in", "on", "at", "to",
            "for", "of", "with", "by", "from", "is", "are", "was", "were",
            "be", "been", "being", "have", "has", "had", "do", "does", "did",
            "will", "would", "could", "should", "may", "might", "shall",
            "this", "that", "these", "those", "it", "its", "not", "no",
        }

        def tokenize(t: str) -> set[str]:
            words = re.findall(r"\b\w+\b", t.lower())
            return {w for w in words if len(w) >= 3 and w not in stop_words}

        set_a = tokenize(text_a)
        set_b = tokenize(text_b)

        if not set_a and not set_b:
            return 1.0  # Both empty -> consider identical
        if not set_a or not set_b:
            return 0.0

        intersection = set_a & set_b
        union = set_a | set_b
        return len(intersection) / len(union)

    # ------------------------------------------------------------------ #
    # Utility helpers
    # ------------------------------------------------------------------ #

    @staticmethod
    def _make_chunk(
        content: str, start_char: int, end_char: int
    ) -> dict[str, Any]:
        """Create a chunk dict with standard fields."""
        return {
            "content": content,
            "start_char": start_char,
            "end_char": end_char,
            "chunk_index": 0,  # Will be assigned after all chunks are created
            "chunk_length": len(content),
            "heading": None,
        }

    @staticmethod
    def _measure(text: str, size_unit: str) -> int:
        """Measure text length in the specified unit (characters or words)."""
        if size_unit == "words":
            return len(text.split())
        return len(text)

    @staticmethod
    def _split_with_offsets(
        text: str, pattern: str
    ) -> list[dict[str, Any]]:
        """
        Split *text* by *pattern*, returning each segment with its start/end
        character offsets in the original text.
        """
        parts: list[dict[str, Any]] = []
        for match in re.finditer(r"(?:(?!{pat}).)+".format(pat=pattern), text, re.DOTALL):
            segment = match.group(0).strip()
            if segment:
                parts.append({
                    "text": segment,
                    "start": match.start(),
                    "end": match.end(),
                })

        # Fallback: if regex produces nothing, split manually
        if not parts:
            segments = re.split(pattern, text)
            offset = 0
            for seg in segments:
                stripped = seg.strip()
                if stripped:
                    # Find actual position in text
                    pos = text.find(seg, offset)
                    if pos == -1:
                        pos = offset
                    parts.append({
                        "text": stripped,
                        "start": pos,
                        "end": pos + len(seg),
                    })
                    offset = pos + len(seg)

        return parts

    @staticmethod
    def _split_into_words_with_offsets(
        text: str,
    ) -> list[dict[str, Any]]:
        """Split text into words, tracking each word's start and end offset."""
        words: list[dict[str, Any]] = []
        for match in re.finditer(r"\S+", text):
            words.append({
                "word": match.group(0),
                "start": match.start(),
                "end": match.end(),
            })
        return words

    @staticmethod
    def _merge_paras(
        paras: list[dict[str, Any]],
    ) -> tuple[str, int, int]:
        """Merge a list of paragraph dicts into a single text span."""
        combined = "\n\n".join(p["text"] for p in paras)
        start = paras[0]["start"]
        end = paras[-1]["end"]
        return combined, start, end

    @staticmethod
    def _merge_sentences(
        sentences: list[dict[str, Any]], source_text: str
    ) -> tuple[str, int, int]:
        """
        Merge a list of sentence dicts into a single text span.

        Uses the original source text to preserve whitespace between sentences.
        """
        start = sentences[0]["start"]
        end = sentences[-1]["end"]
        return source_text[start:end], start, end

    @staticmethod
    def _carry_overlap_paras(
        paras: list[dict[str, Any]], overlap: int, size_unit: str
    ) -> tuple[list[dict[str, Any]], int]:
        """
        Return the trailing paragraph(s) from the previous chunk that
        should be carried over as overlap into the next chunk.
        """
        if overlap <= 0:
            return [], 0

        carried: list[dict[str, Any]] = []
        carried_size = 0

        for para in reversed(paras):
            para_size = len(para["text"]) if size_unit == "characters" else len(para["text"].split())
            if carried_size + para_size > overlap and carried:
                break
            carried.insert(0, para)
            carried_size += para_size

        return carried, carried_size

    @staticmethod
    def _carry_overlap_sentences(
        sentences: list[dict[str, Any]], overlap: int, size_unit: str
    ) -> tuple[list[dict[str, Any]], int]:
        """
        Return trailing sentence(s) for overlap into the next chunk.
        """
        if overlap <= 0:
            return [], 0

        carried: list[dict[str, Any]] = []
        carried_size = 0

        for sent in reversed(sentences):
            sent_size = len(sent["text"]) if size_unit == "characters" else len(sent["text"].split())
            if carried_size + sent_size > overlap and carried:
                break
            carried.insert(0, sent)
            carried_size += sent_size

        return carried, carried_size

    def _prepend_headings(
        self, source_text: str, chunks: list[dict[str, Any]]
    ) -> list[dict[str, Any]]:
        """
        For each chunk that doesn't already have a heading, find the most
        recent heading before its start position and attach it.

        This is useful for strategies like fixed_size and paragraph where
        chunks don't inherently track which section they belong to.
        """
        # Collect all headings and their positions from the source text
        heading_pattern = re.compile(
            r"^(#{1,6}\s+.+|\[SECTION:\s*[^\]]+\]|\[HEADING\]\s*.+)$",
            re.MULTILINE,
        )
        headings: list[tuple[int, str]] = []
        for match in heading_pattern.finditer(source_text):
            title = self._extract_heading_title(match.group(0).strip())
            headings.append((match.start(), title))

        if not headings:
            return chunks

        for chunk in chunks:
            if chunk.get("heading"):
                continue
            # Find the last heading that appears before this chunk's start
            best_heading: str | None = None
            for pos, title in headings:
                if pos <= chunk["start_char"]:
                    best_heading = title
                else:
                    break
            chunk["heading"] = best_heading

        return chunks

    @staticmethod
    def _extract_heading_title(heading_text: str) -> str:
        """
        Extract a clean title string from a heading line.

        Handles:
        - ``# Markdown Heading``  -> ``Markdown Heading``
        - ``[SECTION: Title]``    -> ``Title``
        - ``[HEADING] Title``     -> ``Title``
        """
        # Markdown heading
        md_match = re.match(r"^#{1,6}\s+(.+)$", heading_text)
        if md_match:
            return md_match.group(1).strip()

        # Section marker
        section_match = re.match(r"^\[SECTION:\s*([^\]]+)\]$", heading_text)
        if section_match:
            return section_match.group(1).strip()

        # Heading tag
        heading_match = re.match(r"^\[HEADING\]\s*(.+)$", heading_text)
        if heading_match:
            return heading_match.group(1).strip()

        return heading_text.strip()

    # ------------------------------------------------------------------ #
    # Statistics
    # ------------------------------------------------------------------ #

    @staticmethod
    def _compute_stats(chunks: list[dict[str, Any]]) -> dict[str, Any]:
        """
        Compute aggregate statistics about the chunk set.

        Returns dict with:
            total_chunks – Number of chunks produced.
            avg_size     – Mean chunk length in characters.
            min_size     – Smallest chunk.
            max_size     – Largest chunk.
            median_size  – Median chunk size.
            std_size     – Standard deviation of chunk sizes.
        """
        if not chunks:
            return {
                "total_chunks": 0,
                "avg_size": 0,
                "min_size": 0,
                "max_size": 0,
                "median_size": 0,
                "std_size": 0.0,
            }

        sizes = [c["chunk_length"] for c in chunks]

        return {
            "total_chunks": len(chunks),
            "avg_size": round(statistics.mean(sizes), 2),
            "min_size": min(sizes),
            "max_size": max(sizes),
            "median_size": round(statistics.median(sizes), 2),
            "std_size": round(
                statistics.stdev(sizes) if len(sizes) > 1 else 0.0, 2
            ),
        }

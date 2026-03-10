"""
Text Extraction Service
========================
Responsible for extracting raw text from various document formats (PDF, TXT, MD, DOCX)
and applying configurable cleaning/normalization steps.

Educational Notes:
- Text extraction is the first step in any RAG pipeline. The quality of extracted text
  directly impacts downstream chunking and retrieval quality.
- Different file formats store text in fundamentally different ways:
    * PDF: Text is positioned absolutely on a canvas; extraction must reconstruct reading order.
    * DOCX: XML-based; paragraphs and runs are structured but styles add complexity.
    * TXT/MD: Already plain text, but may need line-break normalization.
- Cleaning steps (header/footer removal, paragraph merging) are critical because raw
  extracted text often contains artifacts that degrade embedding and retrieval quality.
"""

from __future__ import annotations

import os
import re
from collections import Counter
from typing import Any


class ExtractionService:
    """
    Extracts text from supported file types and applies optional cleaning transformations.

    Supported formats: PDF, TXT, MD, DOCX.

    Extraction options (all boolean, passed as a dict):
        - clean_line_breaks: Replace single newlines within paragraphs with spaces.
        - remove_headers_footers: Detect and remove repeated header/footer lines across pages.
        - normalize_spaces: Collapse multiple spaces/tabs into a single space.
        - merge_broken_paragraphs: Join lines that were broken mid-sentence (no sentence-ending punctuation).
        - detect_headings: Tag heading-like lines with a [HEADING] marker for downstream use.
    """

    # ------------------------------------------------------------------ #
    # Public API
    # ------------------------------------------------------------------ #

    async def extract(
        self,
        file_path: str,
        file_type: str,
        options: dict[str, Any],
    ) -> dict[str, Any]:
        """
        Extract and optionally clean text from a document.

        Parameters
        ----------
        file_path : str
            Absolute path to the source file on disk.
        file_type : str
            One of "pdf", "txt", "md", "docx" (case-insensitive).
        options : dict
            Extraction options (see class docstring for available keys).

        Returns
        -------
        dict with keys:
            raw_text        – The text exactly as extracted, before any cleaning.
            cleaned_text    – The text after all requested cleaning steps.
            stats           – Summary statistics about the extracted text.
            page_boundaries – List of character offsets where each page starts (PDF only;
                              empty list for other formats).
        """
        file_type = file_type.lower().strip().lstrip(".")

        # --- Dispatch to format-specific extractor ---
        if file_type == "pdf":
            raw_text, page_boundaries = await self._extract_pdf(file_path)
        elif file_type in ("txt", "md"):
            raw_text = await self._extract_text_file(file_path)
            page_boundaries: list[int] = []
        elif file_type == "docx":
            raw_text = await self._extract_docx(file_path)
            page_boundaries = []
        else:
            raise ValueError(
                f"Unsupported file type: '{file_type}'. "
                f"Supported types: pdf, txt, md, docx."
            )

        # --- Apply cleaning pipeline ---
        cleaned_text = self._clean(raw_text, page_boundaries, options)

        # --- Compute statistics ---
        stats = self._compute_stats(cleaned_text, page_boundaries)

        return {
            "raw_text": raw_text,
            "cleaned_text": cleaned_text,
            "stats": stats,
            "page_boundaries": page_boundaries,
        }

    # ------------------------------------------------------------------ #
    # Format-specific extractors
    # ------------------------------------------------------------------ #

    async def _extract_pdf(self, file_path: str) -> tuple[str, list[int]]:
        """
        Extract text from a PDF page-by-page using *pdfplumber*.

        Why pdfplumber?
        - It exposes per-page text with positional data, which is essential for
          accurate header/footer detection and page-boundary tracking.
        - It handles multi-column layouts better than many alternatives.

        Returns the concatenated text and a list of character offsets marking
        where each page starts in the concatenated string.
        """
        import pdfplumber

        pages_text: list[str] = []
        page_boundaries: list[int] = []
        current_offset = 0

        with pdfplumber.open(file_path) as pdf:
            for page in pdf.pages:
                page_boundaries.append(current_offset)
                text = page.extract_text() or ""
                pages_text.append(text)
                # +1 for the newline we insert between pages
                current_offset += len(text) + 1

        raw_text = "\n".join(pages_text)
        return raw_text, page_boundaries

    async def _extract_text_file(self, file_path: str) -> str:
        """Read a plain-text or Markdown file."""
        with open(file_path, "r", encoding="utf-8", errors="replace") as fh:
            return fh.read()

    async def _extract_docx(self, file_path: str) -> str:
        """
        Extract text from a DOCX file using *python-docx*.

        DOCX stores content in paragraphs and runs (styled spans within a paragraph).
        We join paragraphs with double-newlines to preserve logical structure.
        """
        import docx

        doc = docx.Document(file_path)
        paragraphs = [p.text for p in doc.paragraphs]
        return "\n\n".join(paragraphs)

    # ------------------------------------------------------------------ #
    # Cleaning pipeline
    # ------------------------------------------------------------------ #

    def _clean(
        self,
        text: str,
        page_boundaries: list[int],
        options: dict[str, Any],
    ) -> str:
        """
        Apply each cleaning step *conditionally* based on the options dict.

        The order of operations matters:
        1. Remove headers/footers first (they are noise for every subsequent step).
        2. Merge broken paragraphs (before normalizing spaces so we can detect line breaks).
        3. Clean line breaks.
        4. Normalize spaces.
        5. Detect headings last (so they operate on mostly-clean text).
        """
        if options.get("remove_headers_footers") and page_boundaries:
            text = self._remove_headers_footers(text, page_boundaries)

        if options.get("merge_broken_paragraphs"):
            text = self._merge_broken_paragraphs(text)

        if options.get("clean_line_breaks"):
            text = self._clean_line_breaks(text)

        if options.get("normalize_spaces"):
            text = self._normalize_spaces(text)

        if options.get("detect_headings"):
            text = self._detect_headings(text)

        return text

    # -- Individual cleaning helpers ----------------------------------- #

    def _remove_headers_footers(
        self, text: str, page_boundaries: list[int]
    ) -> str:
        """
        Heuristic: lines that appear on *most* pages (>50 %) in the same position
        (first N or last N lines of a page) are likely headers or footers.

        Algorithm:
        1. Split the full text into per-page chunks using page_boundaries.
        2. Collect the first 3 and last 3 lines of each page.
        3. Lines appearing in >50 % of pages are considered header/footer candidates.
        4. Remove those lines from every page.
        """
        # Reconstruct per-page text
        pages: list[str] = []
        for i, start in enumerate(page_boundaries):
            end = (
                page_boundaries[i + 1] - 1  # -1 to skip the joining newline
                if i + 1 < len(page_boundaries)
                else len(text)
            )
            pages.append(text[start:end])

        if len(pages) < 3:
            # Not enough pages to reliably detect repeated headers/footers
            return text

        num_pages = len(pages)
        threshold = num_pages * 0.5

        # Count occurrences of first/last lines across pages
        header_candidates: Counter[str] = Counter()
        footer_candidates: Counter[str] = Counter()
        candidate_lines = 3  # Check first/last N lines per page

        for page_text in pages:
            lines = page_text.strip().splitlines()
            for line in lines[:candidate_lines]:
                stripped = line.strip()
                if stripped:
                    header_candidates[stripped] += 1
            for line in lines[-candidate_lines:]:
                stripped = line.strip()
                if stripped:
                    footer_candidates[stripped] += 1

        lines_to_remove: set[str] = set()
        for line, count in header_candidates.items():
            if count >= threshold:
                lines_to_remove.add(line)
        for line, count in footer_candidates.items():
            if count >= threshold:
                lines_to_remove.add(line)

        if not lines_to_remove:
            return text

        # Filter out identified header/footer lines from every page
        cleaned_pages: list[str] = []
        for page_text in pages:
            cleaned_lines = [
                line
                for line in page_text.splitlines()
                if line.strip() not in lines_to_remove
            ]
            cleaned_pages.append("\n".join(cleaned_lines))

        return "\n".join(cleaned_pages)

    def _merge_broken_paragraphs(self, text: str) -> str:
        """
        Join lines that were broken mid-sentence.

        Heuristic: if a line does NOT end with sentence-ending punctuation
        (.  !  ?  :  ;) and the next line starts with a lowercase letter,
        they likely belong to the same paragraph and were split by a hard
        line break in the source format.
        """
        lines = text.split("\n")
        merged: list[str] = []
        sentence_end_re = re.compile(r"[.!?:;]\s*$")

        i = 0
        while i < len(lines):
            current = lines[i]

            # Look-ahead: merge with next line if current doesn't end a sentence
            # and next line starts with a lowercase letter (continuation).
            while (
                i + 1 < len(lines)
                and current.strip()
                and not sentence_end_re.search(current.strip())
                and lines[i + 1].strip()
                and lines[i + 1].strip()[0].islower()
            ):
                current = current.rstrip() + " " + lines[i + 1].lstrip()
                i += 1

            merged.append(current)
            i += 1

        return "\n".join(merged)

    def _clean_line_breaks(self, text: str) -> str:
        """
        Replace single newlines (that are *not* paragraph separators) with spaces.

        Double newlines (paragraph boundaries) are preserved.  This is useful
        because many PDF extractors insert a hard newline at every visual line
        break, even within the same paragraph.
        """
        # Protect paragraph breaks (double+ newlines) first
        text = re.sub(r"\n{2,}", "\n\n", text)
        # Replace remaining single newlines with a space
        parts = text.split("\n\n")
        cleaned_parts = [part.replace("\n", " ") for part in parts]
        return "\n\n".join(cleaned_parts)

    def _normalize_spaces(self, text: str) -> str:
        """Collapse runs of whitespace (spaces, tabs) into a single space per line."""
        lines = text.splitlines()
        normalized = []
        for line in lines:
            # Replace tabs with spaces, then collapse multiple spaces
            line = line.replace("\t", " ")
            line = re.sub(r" {2,}", " ", line)
            normalized.append(line.strip())
        return "\n".join(normalized)

    def _detect_headings(self, text: str) -> str:
        """
        Tag heading-like lines with a ``[HEADING]`` prefix.

        Heuristics used (a line is a heading if ANY of the following hold):
        1. It is short (<80 chars) AND in ALL CAPS.
        2. It is short (<80 chars) AND does NOT end with a period.
        3. It already starts with one or more ``#`` characters (Markdown heading).

        Lines that are blank or very short (<3 chars) are skipped.
        """
        lines = text.splitlines()
        result: list[str] = []
        for line in lines:
            stripped = line.strip()
            if len(stripped) < 3:
                result.append(line)
                continue

            is_heading = False

            # Markdown heading
            if re.match(r"^#{1,6}\s+", stripped):
                is_heading = True
            # ALL CAPS short line
            elif len(stripped) < 80 and stripped.isupper() and stripped.isalpha() is False:
                # isupper() is True when all cased chars are uppercase.
                # We also accept lines with numbers/punctuation as long as cased chars are upper.
                if re.search(r"[A-Z]", stripped):
                    is_heading = True
            # Short line not ending with period
            elif len(stripped) < 80 and not stripped.endswith("."):
                # Additional guard: skip lines that look like list items or data
                if not re.match(r"^[-*\d]", stripped):
                    is_heading = True

            if is_heading:
                result.append(f"[HEADING] {stripped}")
            else:
                result.append(line)

        return "\n".join(result)

    # ------------------------------------------------------------------ #
    # Statistics
    # ------------------------------------------------------------------ #

    def _compute_stats(
        self, text: str, page_boundaries: list[int]
    ) -> dict[str, int]:
        """
        Compute summary statistics about the (cleaned) text.

        Returns dict with:
            char_count, line_count, page_count, word_count, paragraph_count
        """
        lines = text.splitlines()
        # Paragraphs are separated by one or more blank lines
        paragraphs = [p.strip() for p in re.split(r"\n{2,}", text) if p.strip()]
        words = text.split()

        return {
            "char_count": len(text),
            "line_count": len(lines),
            "page_count": max(len(page_boundaries), 1),
            "word_count": len(words),
            "paragraph_count": len(paragraphs),
        }

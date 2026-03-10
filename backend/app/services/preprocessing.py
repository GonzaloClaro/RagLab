"""
Text Preprocessing Service
============================
Applies configurable text transformations *after* extraction and *before* chunking.

Educational Notes:
- Preprocessing sits between extraction and chunking in the RAG pipeline.
  Its goal is to normalize text so that embeddings are more consistent and
  retrieval quality improves.
- Why separate from extraction?  Extraction deals with *format-specific*
  concerns (PDF layout, DOCX XML).  Preprocessing deals with *content-level*
  concerns (casing, deduplication, structural tagging) that are format-agnostic.
- Each option is independently togglable so users can experiment with different
  combinations and see how they affect downstream retrieval.
"""

from __future__ import annotations

import re
from typing import Any


class PreprocessingService:
    """
    Applies a configurable pipeline of text transformations.

    Preprocessing options (all boolean, passed as a dict):
        - lowercase:          Convert text to lowercase.
        - normalize_spaces:   Collapse multiple spaces/tabs into one.
        - remove_empty_lines: Strip blank lines from the text.
        - remove_duplicate_lines: Remove consecutively repeated lines.
        - clean_special_chars: Remove non-ASCII characters except common punctuation.
        - preserve_headings:  When lowercasing, keep heading-like lines in their original case.
        - segment_sections:   Insert [SECTION: Title] markers before detected headings.
        - detect_tables:      Wrap table-like regions in [TABLE]...[/TABLE] markers.
        - expand_bullets:     Normalize various bullet characters to a consistent format.
    """

    # ------------------------------------------------------------------ #
    # Public API
    # ------------------------------------------------------------------ #

    async def preprocess(
        self,
        text: str,
        options: dict[str, Any],
    ) -> dict[str, Any]:
        """
        Apply preprocessing transformations to *text* according to *options*.

        Parameters
        ----------
        text : str
            The source text (typically the ``cleaned_text`` from the extraction step).
        options : dict
            Boolean flags controlling which transformations to apply.

        Returns
        -------
        dict with keys:
            original_text  – The unmodified input text.
            processed_text – The text after all requested transformations.
            stats          – Summary of what changed (character deltas, counts).
            options_used   – Echo of the options that were actually applied.
        """
        original_text = text
        changes_made: int = 0

        # The order below is intentional:
        # 1. Structural detection first (tables, sections) so later steps don't
        #    destroy the patterns we look for.
        # 2. Content-level normalization last.

        if options.get("detect_tables"):
            text, count = self._detect_tables(text)
            changes_made += count

        if options.get("segment_sections"):
            text, count = self._segment_sections(text)
            changes_made += count

        if options.get("expand_bullets"):
            text, count = self._expand_bullets(text)
            changes_made += count

        if options.get("clean_special_chars"):
            text, count = self._clean_special_chars(text)
            changes_made += count

        if options.get("lowercase"):
            preserve = options.get("preserve_headings", False)
            text, count = self._lowercase(text, preserve_headings=preserve)
            changes_made += count

        if options.get("normalize_spaces"):
            text, count = self._normalize_spaces(text)
            changes_made += count

        if options.get("remove_empty_lines"):
            text, count = self._remove_empty_lines(text)
            changes_made += count

        if options.get("remove_duplicate_lines"):
            text, count = self._remove_duplicate_lines(text)
            changes_made += count

        stats = self._compute_stats(original_text, text, changes_made)

        return {
            "original_text": original_text,
            "processed_text": text,
            "stats": stats,
            "options_used": {k: v for k, v in options.items() if v},
        }

    # ------------------------------------------------------------------ #
    # Transformation helpers
    # ------------------------------------------------------------------ #

    def _lowercase(
        self, text: str, *, preserve_headings: bool = False
    ) -> tuple[str, int]:
        """
        Convert text to lowercase.

        When *preserve_headings* is True, lines that look like headings
        (start with ``#``, ``[HEADING]``, ``[SECTION:``, or are ALL CAPS
        and short) are kept in their original case.  This is useful because
        headings carry semantic weight and their casing can be meaningful
        for downstream processing.
        """
        if not preserve_headings:
            lowered = text.lower()
            count = sum(1 for a, b in zip(text, lowered) if a != b)
            return lowered, count

        lines = text.splitlines()
        result: list[str] = []
        count = 0

        for line in lines:
            stripped = line.strip()
            is_heading = (
                stripped.startswith("#")
                or stripped.startswith("[HEADING]")
                or stripped.startswith("[SECTION:")
                or (len(stripped) < 80 and stripped.isupper() and len(stripped) > 2)
            )
            if is_heading:
                result.append(line)  # Keep original case
            else:
                lowered = line.lower()
                count += sum(1 for a, b in zip(line, lowered) if a != b)
                result.append(lowered)

        return "\n".join(result), count

    def _normalize_spaces(self, text: str) -> tuple[str, int]:
        """
        Collapse multiple consecutive spaces and tabs into a single space.

        This does NOT touch newlines -- those are handled by other options.
        Normalizing spaces helps produce cleaner embeddings because token
        boundaries become more predictable.
        """
        count = 0
        lines = text.splitlines()
        result: list[str] = []
        for line in lines:
            normalized = re.sub(r"[ \t]{2,}", " ", line)
            count += len(line) - len(normalized)
            result.append(normalized.strip())
        return "\n".join(result), count

    def _remove_empty_lines(self, text: str) -> tuple[str, int]:
        """
        Remove blank lines, collapsing sequences of empty lines into a single
        newline.  A maximum of one blank line is preserved between paragraphs
        to maintain readability.
        """
        original_line_count = text.count("\n")
        # Replace 3+ consecutive newlines with exactly 2 (one blank line)
        text = re.sub(r"\n{3,}", "\n\n", text)
        new_line_count = text.count("\n")
        return text, original_line_count - new_line_count

    def _remove_duplicate_lines(self, text: str) -> tuple[str, int]:
        """
        Remove *consecutively* repeated lines.

        Note: we only remove consecutive duplicates, not all duplicates globally.
        Global deduplication could destroy intentionally repeated content
        (e.g., a refrain in a transcript, or repeated column headers in tables).
        """
        lines = text.splitlines()
        result: list[str] = []
        prev: str | None = None
        removed = 0

        for line in lines:
            if line.strip() == "" or line.strip() != (prev or "").strip():
                result.append(line)
                prev = line
            else:
                removed += 1

        return "\n".join(result), removed

    def _clean_special_chars(self, text: str) -> tuple[str, int]:
        """
        Remove non-ASCII characters except a whitelist of common ones.

        Kept characters (beyond ASCII):
        - Common punctuation: em-dash, en-dash, smart quotes, ellipsis, bullets
        - Accented Latin characters (\\u00C0-\\u024F) for European languages

        Why? Stray Unicode characters (zero-width spaces, control chars, fancy
        symbols from PDF copy) can fragment tokens and hurt embedding quality.
        """
        # Build a pattern that matches characters we want to REMOVE:
        # anything that is not ASCII printable, not a common Unicode range,
        # and not whitespace.
        allowed_pattern = re.compile(
            r"[^\x20-\x7E"  # ASCII printable
            r"\u00C0-\u024F"  # Accented Latin
            r"\u2010-\u2015"  # Hyphens and dashes
            r"\u2018-\u201F"  # Smart quotes
            r"\u2022"  # Bullet
            r"\u2026"  # Ellipsis
            r"\u00A9\u00AE\u2122"  # (c) (R) TM
            r"\n\r\t]"  # Whitespace we want to keep
        )
        cleaned = allowed_pattern.sub("", text)
        removed_count = len(text) - len(cleaned)
        return cleaned, removed_count

    def _segment_sections(self, text: str) -> tuple[str, int]:
        """
        Insert ``[SECTION: <title>]`` markers before lines that look like headings.

        This is useful for downstream chunking: the heading-based chunker can
        split on these markers to create semantically meaningful chunks.

        Detected heading patterns:
        - Markdown headings: ``# Title``, ``## Subtitle``, etc.
        - Lines tagged with ``[HEADING]`` by the extraction service.
        - ALL-CAPS short lines (< 80 chars).
        """
        lines = text.splitlines()
        result: list[str] = []
        count = 0

        for line in lines:
            stripped = line.strip()

            # Markdown heading
            md_match = re.match(r"^(#{1,6})\s+(.+)$", stripped)
            if md_match:
                title = md_match.group(2).strip()
                result.append(f"[SECTION: {title}]")
                result.append(line)
                count += 1
                continue

            # Already tagged heading
            heading_match = re.match(r"^\[HEADING\]\s*(.+)$", stripped)
            if heading_match:
                title = heading_match.group(1).strip()
                result.append(f"[SECTION: {title}]")
                result.append(line)
                count += 1
                continue

            # ALL CAPS short line (likely a section title)
            if (
                len(stripped) > 2
                and len(stripped) < 80
                and stripped.isupper()
                and re.search(r"[A-Z]", stripped)
            ):
                result.append(f"[SECTION: {stripped}]")
                result.append(line)
                count += 1
                continue

            result.append(line)

        return "\n".join(result), count

    def _detect_tables(self, text: str) -> tuple[str, int]:
        """
        Wrap table-like regions in ``[TABLE]``...``[/TABLE]`` markers.

        Heuristic: A line is "table-like" if it contains:
        - 2+ tab characters, OR
        - 2+ pipe (``|``) characters.

        Consecutive table-like lines are grouped into a single table region.
        This helps the chunker avoid splitting tables across chunks.
        """
        lines = text.splitlines()
        result: list[str] = []
        in_table = False
        tables_found = 0
        table_pattern = re.compile(r"(\t.*\t)|(.*\|.*\|)")

        for line in lines:
            is_table_line = bool(table_pattern.search(line))

            if is_table_line and not in_table:
                result.append("[TABLE]")
                in_table = True
                tables_found += 1
            elif not is_table_line and in_table:
                result.append("[/TABLE]")
                in_table = False

            result.append(line)

        # Close any trailing open table
        if in_table:
            result.append("[/TABLE]")

        return "\n".join(result), tables_found

    def _expand_bullets(self, text: str) -> tuple[str, int]:
        """
        Normalize various bullet characters to a consistent ``- `` prefix.

        Input bullet styles handled:
        - Unicode bullets: \\u2022, \\u2023, \\u25E6, \\u25AA, \\u25AB
        - Asterisks used as bullets: ``* item``
        - Numbered items stay unchanged (they carry ordinal meaning).

        Why normalize? Consistent formatting helps embeddings treat list items
        uniformly and makes chunking boundaries more predictable.
        """
        bullet_chars = r"[\u2022\u2023\u25E6\u25AA\u25AB]"
        lines = text.splitlines()
        result: list[str] = []
        count = 0

        for line in lines:
            stripped = line.strip()

            # Unicode bullet at start of line
            match = re.match(rf"^\s*{bullet_chars}\s*(.*)$", line)
            if match:
                result.append(f"- {match.group(1).strip()}")
                count += 1
                continue

            # Asterisk used as bullet (but not markdown bold/italic)
            match = re.match(r"^\s*\*\s+(.+)$", line)
            if match and not stripped.startswith("**"):
                result.append(f"- {match.group(1).strip()}")
                count += 1
                continue

            result.append(line)

        return "\n".join(result), count

    # ------------------------------------------------------------------ #
    # Statistics
    # ------------------------------------------------------------------ #

    def _compute_stats(
        self, original: str, processed: str, changes_made: int
    ) -> dict[str, Any]:
        """
        Compute a summary of changes between original and processed text.

        Returns dict with:
            changes_made        – Total number of individual transformations applied.
            original_char_count – Character count of the original text.
            processed_char_count– Character count after processing.
            char_delta          – Difference (negative means text was shortened).
            original_line_count – Line count before.
            processed_line_count– Line count after.
            line_delta          – Difference in line counts.
        """
        return {
            "changes_made": changes_made,
            "original_char_count": len(original),
            "processed_char_count": len(processed),
            "char_delta": len(processed) - len(original),
            "original_line_count": original.count("\n") + 1,
            "processed_line_count": processed.count("\n") + 1,
            "line_delta": (processed.count("\n") + 1) - (original.count("\n") + 1),
        }

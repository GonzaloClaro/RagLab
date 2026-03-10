"""
Generation Service
====================
The final step in the RAG pipeline: builds prompts from retrieved chunks
and generates answers using an LLM provider.

Educational Notes:
- **The G in RAG.**  Generation takes the retrieved context chunks and
  constructs a prompt that instructs the LLM to answer the user's question
  using *only* the provided context.  This grounding in retrieved evidence
  is what makes RAG powerful compared to pure LLM generation.

- **Prompt engineering matters:**  The way you structure the prompt has a
  huge impact on answer quality.  Key principles:
    * Be explicit about what the model should and shouldn't do.
    * Number the context chunks so the model can cite sources.
    * Include source metadata (heading, filename) so the model can
      reference specific sections.
    * Ask the model to say "I don't know" when the context doesn't
      contain the answer (reduces hallucination).

- **Source attribution:**  Each context chunk is labeled with its source
  (filename, heading, chunk index) so the LLM can cite where information
  came from.  This makes the system transparent and verifiable.

- **Warnings system:**  The service produces warnings for edge cases:
    * No chunks retrieved (query might be off-topic or index is empty).
    * Chunks from restricted sensitivity levels included.
    * Mock LLM in use (no real generation happening).
  These help the user understand the quality and limitations of the response.

- **Separation of concerns:**  The GenerationService doesn't do retrieval
  itself -- it delegates to the RetrievalService.  This makes both services
  independently testable and swappable.
"""

from __future__ import annotations

import time
from typing import Any

from sqlalchemy.orm import Session

from app.providers.base import LLMProvider
from app.services.retrieval import RetrievalService


class GenerationService:
    """
    Orchestrates the full RAG pipeline: retrieve relevant chunks, build
    a structured prompt, and generate an answer via the LLM provider.

    Pipeline:
        User Query
          -> RetrievalService.search()   -> relevant chunks
          -> _build_prompt()             -> structured LLM prompt
          -> LLMProvider.generate()      -> answer text
          -> _build_response()           -> formatted response with metadata
    """

    def __init__(
        self,
        llm_provider: LLMProvider,
        retrieval_service: RetrievalService,
    ):
        """
        Parameters
        ----------
        llm_provider : LLMProvider
            The language model used to generate answers
            (e.g., MockLLMProvider or OllamaLLMProvider).
        retrieval_service : RetrievalService
            The service that finds relevant chunks for a query.
        """
        self.llm_provider = llm_provider
        self.retrieval_service = retrieval_service

    # ------------------------------------------------------------------ #
    # Public API
    # ------------------------------------------------------------------ #

    async def generate_answer(
        self,
        query: str,
        document_ids: list[str] | None,
        retrieval_strategy: str,
        top_k: int,
        metadata_filters: dict | None,
        sensitivity_filter: list[str] | None,
        show_prompt: bool,
        db: Session,
    ) -> dict:
        """
        Execute the full RAG pipeline: retrieve, build prompt, generate.

        Parameters
        ----------
        query : str
            The user's natural-language question.
        document_ids : list[str] | None
            Restrict retrieval to these documents.  None = search all.
        retrieval_strategy : str
            Which retrieval strategy to use ("naive", "filtered", "bm25", "hybrid").
        top_k : int
            How many chunks to retrieve as context.
        metadata_filters : dict | None
            Metadata-based filtering criteria for retrieval.
        sensitivity_filter : list[str] | None
            Allowed sensitivity levels (e.g., ["public"]).
        show_prompt : bool
            If True, include the full prompt in the response (useful for
            educational purposes -- lets users see exactly what the LLM receives).
        db : Session
            SQLAlchemy database session.

        Returns
        -------
        dict
            Complete response with: answer, query, retrieved_chunks,
            prompt_used (if show_prompt), retrieval_strategy, llm_provider,
            generation_time_ms, and warnings.
        """
        start_time = time.time()
        warnings: list[str] = []

        # ── Step 1: Retrieve relevant chunks ──
        # The retrieval service handles embedding the query, searching the
        # vector store, and applying any filters.
        retrieval_result = await self.retrieval_service.search(
            query=query,
            document_ids=document_ids,
            strategy=retrieval_strategy,
            top_k=top_k,
            metadata_filters=metadata_filters,
            sensitivity_filter=sensitivity_filter,
            hybrid_alpha=0.5,  # Default for hybrid; could be parameterized
            db=db,
        )

        retrieved_chunks = retrieval_result.get("results", [])

        # ── Step 2: Collect warnings ──
        # Warn about potential issues that affect answer quality.
        if not retrieved_chunks:
            warnings.append(
                "No relevant chunks were retrieved for this query. "
                "The answer may be based on no context. Try rephrasing "
                "your question, adjusting filters, or checking that the "
                "document has been indexed."
            )

        # Check if any chunks have restricted sensitivity
        sensitivity_levels = {c.get("sensitivity", "public") for c in retrieved_chunks}
        restricted = sensitivity_levels - {"public"}
        if restricted:
            warnings.append(
                f"Some retrieved chunks have restricted sensitivity levels: "
                f"{', '.join(sorted(restricted))}. Ensure you have appropriate "
                f"access to view this information."
            )

        # Warn if using mock LLM
        if "mock" in self.llm_provider.get_name().lower():
            warnings.append(
                "Using the Mock LLM provider. Responses are template-based, "
                "not AI-generated. Connect a real LLM (e.g., Ollama) for "
                "actual natural language generation."
            )

        # Warn if LLM is not available
        if not self.llm_provider.is_available() and "mock" not in self.llm_provider.get_name().lower():
            warnings.append(
                f"The LLM provider '{self.llm_provider.get_name()}' is not "
                f"currently available. Check that it is running and accessible."
            )

        # ── Step 3: Build the prompt ──
        # The prompt is structured to clearly separate the system instruction,
        # the retrieved context, and the user's question.
        prompt = self._build_prompt(query, retrieved_chunks)

        # ── Step 4: Generate the answer ──
        # Send the prompt to the LLM and get the response.
        answer = await self.llm_provider.generate(prompt)

        elapsed_ms = (time.time() - start_time) * 1000

        # ── Step 5: Build the response ──
        response = {
            "answer": answer,
            "query": query,
            "retrieved_chunks": retrieved_chunks,
            "prompt_used": prompt if show_prompt else None,
            "retrieval_strategy": retrieval_strategy,
            "llm_provider": self.llm_provider.get_name(),
            "generation_time_ms": round(elapsed_ms, 2),
            "warnings": warnings,
        }

        return response

    # ------------------------------------------------------------------ #
    # Prompt construction
    # ------------------------------------------------------------------ #

    def _build_prompt(
        self,
        query: str,
        chunks: list[dict],
    ) -> str:
        """
        Build a structured prompt for the LLM from the query and retrieved chunks.

        The prompt follows a clear template designed for educational transparency:

        1. **System instruction**: Tells the LLM its role, how to use the
           context, and how to handle cases where the context is insufficient.

        2. **Context section**: Each retrieved chunk is numbered and labeled
           with its source metadata (filename, heading, chunk index, sensitivity).
           This enables the LLM to cite specific sources in its answer.

        3. **User question**: The original query, clearly separated from context.

        Educational note:
            This prompt structure is intentionally verbose and transparent.
            In production, you might use shorter prompts to save tokens,
            but for learning purposes it's valuable to see exactly how the
            prompt is composed and what information the LLM receives.
        """
        parts: list[str] = []

        # ── System instruction ──
        parts.append(
            "System: You are a helpful assistant that answers questions based on "
            "the provided context. Follow these rules:\n"
            "1. Answer the question using ONLY the information in the context below.\n"
            "2. If the context does not contain enough information to answer, "
            "say so clearly.\n"
            "3. Cite your sources by referencing the chunk numbers (e.g., [Chunk 1]).\n"
            "4. Be concise but thorough.\n"
            "5. If multiple chunks provide relevant information, synthesize them "
            "into a coherent answer.\n"
        )

        # ── Context section ──
        if chunks:
            parts.append("Context:")
            parts.append("=" * 60)

            for i, chunk in enumerate(chunks, 1):
                # Build a source attribution header for each chunk
                source_parts: list[str] = []

                filename = chunk.get("filename", "")
                if filename:
                    source_parts.append(f"File: {filename}")

                heading = chunk.get("heading")
                if heading:
                    source_parts.append(f"Section: {heading}")

                chunk_index = chunk.get("chunk_index", "?")
                source_parts.append(f"Chunk #{chunk_index}")

                sensitivity = chunk.get("sensitivity", "public")
                if sensitivity != "public":
                    source_parts.append(f"Sensitivity: {sensitivity}")

                source_line = " | ".join(source_parts)
                content = chunk.get("content", "")
                score = chunk.get("score", 0.0)

                parts.append(
                    f"\n[Chunk {i}] ({source_line}) "
                    f"[Relevance: {score:.4f}]\n"
                    f"{content}"
                )

            parts.append("\n" + "=" * 60)
        else:
            parts.append(
                "Context:\n"
                "(No relevant context chunks were found for this query.)\n"
            )

        # ── User question ──
        parts.append(f"\nQuestion: {query}")

        # ── Answer instruction ──
        parts.append(
            "\nAnswer the question based on the context above. "
            "If citing information, reference the chunk number."
        )

        return "\n".join(parts)

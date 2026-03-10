"""FastAPI router for RAG answer generation."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_embedding_provider, get_llm_provider, get_vector_store
from app.models.schemas import GenerationRequest, GenerationResponse
from app.services.generation import GenerationService
from app.services.retrieval import RetrievalService

router = APIRouter(prefix="/api/generation", tags=["Generation"])


@router.post("/answer", response_model=GenerationResponse)
async def generate_answer(
    body: GenerationRequest,
    db: Session = Depends(get_db),
):
    """Generate an answer using the full RAG pipeline.

    Steps:
    1. Retrieve relevant chunks using the specified retrieval strategy.
    2. Build a structured prompt from the retrieved context.
    3. Generate an answer via the configured LLM provider.

    The response includes the answer, retrieved chunks, the prompt used
    (if ``show_prompt`` is True), and any warnings about the generation.
    """
    retrieval_service = RetrievalService(
        embedding_provider=get_embedding_provider(),
        vector_store=get_vector_store(),
    )
    generation_service = GenerationService(
        llm_provider=get_llm_provider(),
        retrieval_service=retrieval_service,
    )

    try:
        result = await generation_service.generate_answer(
            query=body.query,
            document_ids=body.document_ids,
            retrieval_strategy=body.retrieval_strategy,
            top_k=body.top_k,
            metadata_filters=body.metadata_filters,
            sensitivity_filter=body.sensitivity_filter,
            show_prompt=body.show_prompt,
            db=db,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    return GenerationResponse(**result)

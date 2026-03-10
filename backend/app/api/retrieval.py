"""FastAPI router for chunk retrieval (search)."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_embedding_provider, get_vector_store
from app.models.schemas import SearchRequest, SearchResponse
from app.services.retrieval import RetrievalService

router = APIRouter(prefix="/api/retrieval", tags=["Retrieval"])


@router.post("/search", response_model=SearchResponse)
async def search_chunks(
    body: SearchRequest,
    db: Session = Depends(get_db),
):
    """Search for relevant chunks using the specified retrieval strategy.

    Supported strategies:
    - **naive**: Pure vector similarity search.
    - **filtered**: Vector similarity with metadata-based filtering.
    - **bm25**: Classic keyword-based retrieval using BM25 scoring.
    - **hybrid**: Weighted combination of vector + BM25 scores.
    """
    retrieval_service = RetrievalService(
        embedding_provider=get_embedding_provider(),
        vector_store=get_vector_store(),
    )

    try:
        result = await retrieval_service.search(
            query=body.query,
            document_ids=body.document_ids,
            strategy=body.strategy,
            top_k=body.top_k,
            metadata_filters=body.metadata_filters,
            sensitivity_filter=body.sensitivity_filter,
            hybrid_alpha=body.hybrid_alpha,
            db=db,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    return SearchResponse(**result)

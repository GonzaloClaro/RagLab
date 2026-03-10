"""FastAPI router for document indexing (embedding + vector store)."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_embedding_provider, get_vector_store
from app.models.chunk import Chunk
from app.models.schemas import IndexingResponse, IndexStatusResponse
from app.services.indexing import IndexingService

router = APIRouter(prefix="/api/indexing", tags=["Indexing"])


def _get_indexing_service() -> IndexingService:
    """Build an IndexingService from the configured providers."""
    return IndexingService(
        embedding_provider=get_embedding_provider(),
        vector_store=get_vector_store(),
    )


def _load_chunks(document_id: str, db: Session) -> list[dict]:
    """Load all chunks for a document from the database as dicts."""
    chunks = (
        db.query(Chunk)
        .filter(Chunk.document_id == document_id)
        .order_by(Chunk.chunk_index)
        .all()
    )
    return [
        {
            "id": c.id,
            "chunk_index": c.chunk_index,
            "content": c.content,
            "heading": c.heading,
            "section": c.section,
            "page_number": c.page_number,
            "sensitivity": c.sensitivity or "public",
            "category": c.category,
            "tags": c.tags or [],
        }
        for c in chunks
    ]


@router.post("/{document_id}", response_model=IndexingResponse)
async def index_document(
    document_id: str,
    db: Session = Depends(get_db),
):
    """Index a document's chunks by generating embeddings and storing them
    in the vector database.

    The document must have chunks (run chunking first).  Embeddings are
    generated using the configured embedding provider and stored in the
    configured vector store.
    """
    chunk_dicts = _load_chunks(document_id, db)
    if not chunk_dicts:
        raise HTTPException(
            status_code=404,
            detail=f"No chunks found for document {document_id}. "
            "Run chunking first.",
        )

    service = _get_indexing_service()
    result = await service.index_chunks(document_id, chunk_dicts, db)
    return IndexingResponse(**result)


@router.get("/{document_id}/status", response_model=IndexStatusResponse)
async def get_index_status(
    document_id: str,
    db: Session = Depends(get_db),
):
    """Get the indexing status for a document.

    Returns whether the document has been indexed, how many chunks are
    in the index, the embedding dimensions, and timestamps.
    """
    service = _get_indexing_service()
    result = await service.get_index_status(document_id, db)
    return IndexStatusResponse(**result)


@router.get("/{document_id}/embeddings-2d")
async def get_embeddings_2d(
    document_id: str,
    db: Session = Depends(get_db),
):
    """Get 2D PCA projections of chunk embeddings for visualization.

    Returns a list of points with x, y coordinates, labels, and
    metadata for each chunk.  Useful for visualizing how chunks cluster
    in the embedding space.
    """
    service = _get_indexing_service()
    result = await service.get_embeddings_2d(document_id, db)

    if not result["points"]:
        raise HTTPException(
            status_code=404,
            detail=f"No chunks found for document {document_id}. "
            "Run chunking and indexing first.",
        )

    return result


@router.post("/{document_id}/reindex", response_model=IndexingResponse)
async def reindex_document(
    document_id: str,
    db: Session = Depends(get_db),
):
    """Reindex a document after changes to chunks or metadata.

    Clears existing index data for the document and rebuilds from
    scratch using the current chunks.
    """
    chunk_dicts = _load_chunks(document_id, db)
    if not chunk_dicts:
        raise HTTPException(
            status_code=404,
            detail=f"No chunks found for document {document_id}. "
            "Run chunking first.",
        )

    service = _get_indexing_service()
    result = await service.reindex(document_id, chunk_dicts, db)
    return IndexingResponse(**result)

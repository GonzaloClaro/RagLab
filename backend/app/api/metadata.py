"""FastAPI router for chunk metadata management."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.chunk import Chunk
from app.models.schemas import ChunkData, MetadataUpdate, SensitivityRequest
from app.services.metadata import MetadataService

router = APIRouter(prefix="/api/metadata", tags=["Metadata"])

metadata_service = MetadataService()


@router.put("/chunks/{chunk_id}", response_model=ChunkData)
async def update_chunk_metadata(
    chunk_id: str,
    body: MetadataUpdate,
    db: Session = Depends(get_db),
):
    """Update metadata fields for a single chunk.

    Only the fields present in the request body are modified; others are
    left unchanged.  Supported fields: heading, section, category, tags,
    sensitivity, custom_metadata.
    """
    updates = body.model_dump(exclude_none=True)
    if not updates:
        raise HTTPException(
            status_code=400,
            detail="No metadata fields provided for update.",
        )

    result = await metadata_service.update_chunk_metadata(chunk_id, updates, db)

    if "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])

    # Reload the full chunk from DB to return a complete ChunkData response.
    chunk = db.query(Chunk).filter(Chunk.id == chunk_id).first()
    return ChunkData(
        id=chunk.id,
        chunk_index=chunk.chunk_index,
        content=chunk.content,
        start_char=chunk.start_char or 0,
        end_char=chunk.end_char or 0,
        chunk_length=chunk.chunk_length or len(chunk.content),
        heading=chunk.heading,
        section=chunk.section,
        page_number=chunk.page_number,
        sensitivity=chunk.sensitivity or "public",
        category=chunk.category,
        tags=chunk.tags,
        custom_metadata=chunk.custom_metadata,
    )


@router.post("/sensitivity/{document_id}", response_model=list[ChunkData])
async def classify_sensitivity(
    document_id: str,
    body: SensitivityRequest,
    db: Session = Depends(get_db),
):
    """Classify sensitivity for all chunks of a document.

    Scans each chunk's content against keyword/regex rules and assigns a
    sensitivity level (public, internal, or confidential).  Updated
    sensitivity values are persisted to the database.
    """
    chunks = (
        db.query(Chunk)
        .filter(Chunk.document_id == document_id)
        .order_by(Chunk.chunk_index)
        .all()
    )

    if not chunks:
        raise HTTPException(
            status_code=404,
            detail=f"No chunks found for document {document_id}. "
            "Run chunking first.",
        )

    # Convert ORM objects to dicts for the service layer.
    chunk_dicts = [
        {
            "id": c.id,
            "chunk_index": c.chunk_index,
            "content": c.content,
            "start_char": c.start_char or 0,
            "end_char": c.end_char or 0,
            "chunk_length": c.chunk_length or len(c.content),
            "heading": c.heading,
            "section": c.section,
            "page_number": c.page_number,
            "sensitivity": c.sensitivity or "public",
            "category": c.category,
            "tags": c.tags,
            "custom_metadata": c.custom_metadata,
        }
        for c in chunks
    ]

    # Run sensitivity classification.
    rules = body.rules if body.rules else None
    classified = await metadata_service.classify_sensitivity(chunk_dicts, rules)

    # Persist updated sensitivity values back to the database.
    for chunk_dict, chunk_obj in zip(classified, chunks):
        chunk_obj.sensitivity = chunk_dict["sensitivity"]

    db.commit()

    # Build response list.
    return [
        ChunkData(
            id=c.id,
            chunk_index=c.chunk_index,
            content=c.content,
            start_char=c.start_char or 0,
            end_char=c.end_char or 0,
            chunk_length=c.chunk_length or len(c.content),
            heading=c.heading,
            section=c.section,
            page_number=c.page_number,
            sensitivity=c.sensitivity or "public",
            category=c.category,
            tags=c.tags,
            custom_metadata=c.custom_metadata,
        )
        for c in chunks
    ]

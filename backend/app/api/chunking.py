"""FastAPI router for document chunking."""

import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.document import Document
from app.models.chunk import Chunk
from app.models.schemas import ChunkingOptions, ChunkingResponse, ChunkData
from app.services.chunking import ChunkingService

router = APIRouter(prefix="/api/chunking", tags=["Chunking"])

chunking_service = ChunkingService()


@router.post("/{document_id}", response_model=ChunkingResponse)
async def chunk_document(
    document_id: str,
    options: ChunkingOptions,
    db: Session = Depends(get_db),
):
    """Chunk a document's text into smaller pieces.

    Uses ``processed_text`` if available, otherwise falls back to
    ``raw_text``.  The document must have at least one of these populated
    (i.e., extraction must have been run).

    Any previously stored chunks for this document are deleted before the
    new ones are saved.
    """
    doc = db.query(Document).filter(Document.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")

    source_text = doc.processed_text or doc.raw_text
    if not source_text:
        raise HTTPException(
            status_code=400,
            detail="Document has no text. Run extraction (and optionally preprocessing) first.",
        )

    options_dict = options.model_dump()

    try:
        result = await chunking_service.chunk(
            text=source_text,
            options=options_dict,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    # Delete old chunks for this document
    db.query(Chunk).filter(Chunk.document_id == document_id).delete()

    # Persist new chunks
    chunk_responses: list[ChunkData] = []
    for chunk_dict in result["chunks"]:
        chunk_id = str(uuid.uuid4())
        chunk_obj = Chunk(
            id=chunk_id,
            document_id=document_id,
            chunk_index=chunk_dict["chunk_index"],
            content=chunk_dict["content"],
            start_char=chunk_dict.get("start_char", 0),
            end_char=chunk_dict.get("end_char", 0),
            chunk_length=chunk_dict.get("chunk_length", len(chunk_dict["content"])),
            heading=chunk_dict.get("heading"),
            chunking_strategy=options.strategy,
            chunking_options=options_dict,
        )
        db.add(chunk_obj)

        chunk_responses.append(
            ChunkData(
                id=chunk_id,
                chunk_index=chunk_dict["chunk_index"],
                content=chunk_dict["content"],
                start_char=chunk_dict.get("start_char", 0),
                end_char=chunk_dict.get("end_char", 0),
                chunk_length=chunk_dict.get("chunk_length", len(chunk_dict["content"])),
                heading=chunk_dict.get("heading"),
            )
        )

    db.commit()

    return ChunkingResponse(
        chunks=chunk_responses,
        stats=result["stats"],
        options_used=options_dict,
    )


@router.get("/{document_id}", response_model=list[ChunkData])
async def get_chunks(document_id: str, db: Session = Depends(get_db)):
    """Retrieve all stored chunks for a document, ordered by chunk index."""
    doc = db.query(Document).filter(Document.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")

    chunks = (
        db.query(Chunk)
        .filter(Chunk.document_id == document_id)
        .order_by(Chunk.chunk_index)
        .all()
    )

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
            sensitivity=c.sensitivity,
            category=c.category,
            tags=c.tags,
            custom_metadata=c.custom_metadata,
        )
        for c in chunks
    ]

"""FastAPI router for document management (upload, list, detail, delete)."""

import os
import shutil
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models.document import Document
from app.models.chunk import Chunk, IndexState
from app.models.schemas import DocumentResponse, DocumentDetailResponse

router = APIRouter(prefix="/api/documents", tags=["Documents"])

SUPPORTED_EXTENSIONS = {"pdf", "txt", "md", "docx"}


def _file_type_from_name(filename: str) -> str:
    """Derive the normalised file type from a filename's extension."""
    ext = Path(filename).suffix.lower().lstrip(".")
    if ext not in SUPPORTED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type '.{ext}'. Supported: {', '.join(sorted(SUPPORTED_EXTENSIONS))}",
        )
    return ext


def _doc_to_response(doc: Document) -> DocumentResponse:
    """Convert a Document ORM instance to its API response schema."""
    return DocumentResponse(
        id=doc.id,
        filename=doc.filename,
        file_type=doc.file_type,
        file_size=doc.file_size,
        uploaded_at=doc.uploaded_at,
        page_count=doc.page_count,
        text_length=doc.text_length,
        sensitivity=doc.sensitivity,
        has_raw_text=doc.raw_text is not None,
        has_processed_text=doc.processed_text is not None,
        has_chunks=False,  # filled below when needed
    )


# ── Endpoints ────────────────────────────────────────────────────────


@router.post("/upload", response_model=DocumentResponse, status_code=201)
async def upload_document(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    """Upload a document file.

    Accepts multipart/form-data.  The file is persisted to the configured
    upload directory and a corresponding ``Document`` record is created in
    the database.
    """
    if not file.filename:
        raise HTTPException(status_code=400, detail="Filename is required.")

    file_type = _file_type_from_name(file.filename)
    doc_id = str(uuid.uuid4())

    # Ensure the upload directory exists
    settings.ensure_dirs()

    # Build destination path and persist the file
    dest_path = os.path.join(settings.upload_dir, f"{doc_id}_{file.filename}")
    with open(dest_path, "wb") as buf:
        shutil.copyfileobj(file.file, buf)

    file_size = os.path.getsize(dest_path)

    doc = Document(
        id=doc_id,
        filename=file.filename,
        file_type=file_type,
        file_size=file_size,
        file_path=dest_path,
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)

    return _doc_to_response(doc)


@router.get("/", response_model=list[DocumentResponse])
async def list_documents(db: Session = Depends(get_db)):
    """Return a list of all uploaded documents with basic metadata."""
    docs = db.query(Document).order_by(Document.uploaded_at.desc()).all()
    responses = []
    for doc in docs:
        resp = _doc_to_response(doc)
        has_chunks = db.query(Chunk).filter(Chunk.document_id == doc.id).first() is not None
        resp.has_chunks = has_chunks
        responses.append(resp)
    return responses


@router.get("/{document_id}", response_model=DocumentDetailResponse)
async def get_document(document_id: str, db: Session = Depends(get_db)):
    """Get full details for a single document, including extracted and processed text."""
    doc = db.query(Document).filter(Document.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")

    has_chunks = db.query(Chunk).filter(Chunk.document_id == doc.id).first() is not None

    return DocumentDetailResponse(
        id=doc.id,
        filename=doc.filename,
        file_type=doc.file_type,
        file_size=doc.file_size,
        uploaded_at=doc.uploaded_at,
        page_count=doc.page_count,
        text_length=doc.text_length,
        sensitivity=doc.sensitivity,
        has_raw_text=doc.raw_text is not None,
        has_processed_text=doc.processed_text is not None,
        has_chunks=has_chunks,
        raw_text=doc.raw_text,
        processed_text=doc.processed_text,
        extraction_options=doc.extraction_options,
        preprocessing_options=doc.preprocessing_options,
    )


@router.delete("/{document_id}", status_code=204)
async def delete_document(document_id: str, db: Session = Depends(get_db)):
    """Delete a document together with its chunks, index state, and file on disk."""
    doc = db.query(Document).filter(Document.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")

    # Remove chunks
    db.query(Chunk).filter(Chunk.document_id == document_id).delete()

    # Remove index state
    db.query(IndexState).filter(IndexState.document_id == document_id).delete()

    # Remove file from disk (best-effort)
    if doc.file_path and os.path.exists(doc.file_path):
        os.remove(doc.file_path)

    db.delete(doc)
    db.commit()

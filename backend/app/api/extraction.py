"""FastAPI router for text extraction from uploaded documents."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.document import Document
from app.models.schemas import ExtractionOptions, ExtractionResponse
from app.services.extraction import ExtractionService

router = APIRouter(prefix="/api/extraction", tags=["Extraction"])

extraction_service = ExtractionService()


@router.post("/{document_id}", response_model=ExtractionResponse)
async def extract_text(
    document_id: str,
    options: ExtractionOptions,
    db: Session = Depends(get_db),
):
    """Extract text from a document's source file.

    Calls the extraction service with the provided options, then persists
    the raw text and the options used back to the document record.  Returns
    both the raw and cleaned text together with extraction statistics.
    """
    doc = db.query(Document).filter(Document.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")

    options_dict = options.model_dump()

    try:
        result = await extraction_service.extract(
            file_path=doc.file_path,
            file_type=doc.file_type,
            options=options_dict,
        )
    except FileNotFoundError:
        raise HTTPException(
            status_code=404,
            detail=f"Source file not found on disk: {doc.file_path}",
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    # Persist extraction results to the document record
    doc.raw_text = result["cleaned_text"]
    doc.text_length = len(result["cleaned_text"])
    doc.extraction_options = options_dict
    db.commit()
    db.refresh(doc)

    return ExtractionResponse(
        raw_text=result["raw_text"],
        cleaned_text=result["cleaned_text"],
        stats=result["stats"],
        options_used=options_dict,
    )

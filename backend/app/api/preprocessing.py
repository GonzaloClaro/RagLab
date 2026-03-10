"""FastAPI router for text preprocessing."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.document import Document
from app.models.schemas import PreprocessingOptions, PreprocessingResponse
from app.services.preprocessing import PreprocessingService

router = APIRouter(prefix="/api/preprocessing", tags=["Preprocessing"])

preprocessing_service = PreprocessingService()


@router.post("/{document_id}", response_model=PreprocessingResponse)
async def preprocess_text(
    document_id: str,
    options: PreprocessingOptions,
    db: Session = Depends(get_db),
):
    """Preprocess the extracted text of a document.

    The document must have been extracted first (``raw_text`` must exist).
    Applies the requested transformations via the preprocessing service and
    persists the resulting ``processed_text`` and options to the database.
    """
    doc = db.query(Document).filter(Document.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")

    if not doc.raw_text:
        raise HTTPException(
            status_code=400,
            detail="Document has no extracted text. Run extraction first.",
        )

    options_dict = options.model_dump()

    result = await preprocessing_service.preprocess(
        text=doc.raw_text,
        options=options_dict,
    )

    # Persist preprocessing results
    doc.processed_text = result["processed_text"]
    doc.preprocessing_options = options_dict
    db.commit()
    db.refresh(doc)

    return PreprocessingResponse(
        original_text=result["original_text"],
        processed_text=result["processed_text"],
        stats=result["stats"],
        options_used=options_dict,
    )

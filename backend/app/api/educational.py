"""FastAPI router for educational content."""

from fastapi import APIRouter, HTTPException, Query

from app.educational.content import get_educational_content

router = APIRouter(prefix="/api/educational", tags=["Educational"])

VALID_STAGES = {
    "extraction",
    "preprocessing",
    "chunking",
    "metadata",
    "indexing",
    "retrieval",
    "generation",
    "sensitivity",
}

VALID_LANGS = {"es", "en", "pt"}


@router.get("/{stage}")
async def get_stage_content(stage: str, lang: str = Query("es")):
    """Get educational content for a specific pipeline stage.

    Valid stages: extraction, preprocessing, chunking, metadata,
    indexing, retrieval, generation, sensitivity.

    Query params:
        lang: Language code ('es', 'en', 'pt'). Defaults to 'es'.
    """
    if stage not in VALID_STAGES:
        raise HTTPException(
            status_code=404,
            detail=f"Stage '{stage}' not found. Valid stages: "
            + ", ".join(sorted(VALID_STAGES)),
        )

    # Normalize and validate language
    lang = lang.lower()[:2]
    if lang not in VALID_LANGS:
        lang = "es"

    content = get_educational_content(stage, lang=lang)
    return content

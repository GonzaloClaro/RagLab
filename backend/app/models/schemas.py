"""Pydantic schemas for API request/response validation."""

from datetime import datetime
from pydantic import BaseModel, Field


# ── Document schemas ──

class DocumentResponse(BaseModel):
    id: str
    filename: str
    file_type: str
    file_size: int
    uploaded_at: datetime
    page_count: int | None = None
    text_length: int | None = None
    sensitivity: str = "public"
    has_raw_text: bool = False
    has_processed_text: bool = False
    has_chunks: bool = False

    class Config:
        from_attributes = True


class DocumentDetailResponse(DocumentResponse):
    raw_text: str | None = None
    processed_text: str | None = None
    extraction_options: dict | None = None
    preprocessing_options: dict | None = None


# ── Extraction schemas ──

class ExtractionOptions(BaseModel):
    clean_line_breaks: bool = True
    remove_headers_footers: bool = False
    normalize_spaces: bool = True
    merge_broken_paragraphs: bool = True
    detect_headings: bool = True


class ExtractionResponse(BaseModel):
    raw_text: str
    cleaned_text: str
    stats: dict  # char_count, line_count, etc.
    options_used: dict


# ── Preprocessing schemas ──

class PreprocessingOptions(BaseModel):
    lowercase: bool = False
    normalize_spaces: bool = True
    remove_empty_lines: bool = True
    remove_duplicate_lines: bool = False
    clean_special_chars: bool = False
    preserve_headings: bool = True
    segment_sections: bool = False
    detect_tables: bool = False
    expand_bullets: bool = False


class PreprocessingResponse(BaseModel):
    original_text: str
    processed_text: str
    stats: dict
    options_used: dict


# ── Chunking schemas ──

class ChunkingOptions(BaseModel):
    strategy: str = "fixed_size"  # fixed_size, paragraph, heading, semantic
    chunk_size: int = 500
    overlap: int = 50
    separators: list[str] = Field(default_factory=lambda: ["\n\n", "\n", ". ", " "])
    preserve_headings: bool = True
    size_unit: str = "characters"  # characters or tokens_approx


class ChunkData(BaseModel):
    id: str
    chunk_index: int
    content: str
    start_char: int
    end_char: int
    chunk_length: int
    heading: str | None = None
    section: str | None = None
    page_number: int | None = None
    sensitivity: str = "public"
    category: str | None = None
    tags: list[str] | None = None
    custom_metadata: dict | None = None

    class Config:
        from_attributes = True


class ChunkingResponse(BaseModel):
    chunks: list[ChunkData]
    stats: dict  # total_chunks, avg_size, min_size, max_size, etc.
    options_used: dict


# ── Metadata schemas ──

class MetadataUpdate(BaseModel):
    heading: str | None = None
    section: str | None = None
    category: str | None = None
    tags: list[str] | None = None
    sensitivity: str | None = None
    custom_metadata: dict | None = None


class SensitivityRequest(BaseModel):
    rules: dict = Field(default_factory=dict)  # keyword-based rules


# ── Indexing schemas ──

class IndexingResponse(BaseModel):
    document_id: str
    chunks_indexed: int
    embedding_dimensions: int
    embedding_provider: str
    indexing_time_ms: float


class IndexStatusResponse(BaseModel):
    document_id: str
    is_indexed: bool
    chunks_indexed: int = 0
    embedding_dimensions: int | None = None
    embedding_provider: str | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None


# ── Retrieval schemas ──

class SearchRequest(BaseModel):
    query: str
    document_ids: list[str] | None = None  # None = search all
    strategy: str = "naive"  # naive, filtered, bm25, hybrid
    top_k: int = 5
    metadata_filters: dict | None = None
    sensitivity_filter: list[str] | None = None  # allowed sensitivity levels
    hybrid_alpha: float = 0.5  # weight for vector vs BM25 in hybrid


class SearchResult(BaseModel):
    chunk_id: str
    chunk_index: int
    content: str
    score: float
    document_id: str
    filename: str
    heading: str | None = None
    section: str | None = None
    sensitivity: str = "public"
    match_type: str = "vector"  # vector, bm25, hybrid


class SearchResponse(BaseModel):
    results: list[SearchResult]
    query: str
    strategy: str
    total_chunks_searched: int
    search_time_ms: float


# ── Generation schemas ──

class GenerationRequest(BaseModel):
    query: str
    document_ids: list[str] | None = None
    retrieval_strategy: str = "naive"
    top_k: int = 5
    metadata_filters: dict | None = None
    sensitivity_filter: list[str] | None = None
    show_prompt: bool = True
    view_mode: str = "detailed"  # simple or detailed


class GenerationResponse(BaseModel):
    answer: str
    query: str
    retrieved_chunks: list[SearchResult]
    prompt_used: str | None = None
    retrieval_strategy: str
    llm_provider: str
    generation_time_ms: float
    warnings: list[str] = Field(default_factory=list)


# ── Educational schemas ──

class EducationalContent(BaseModel):
    stage: str
    title: str
    description: str
    key_concepts: list[dict]  # [{title, explanation}]
    pros_cons: list[dict] | None = None  # [{option, pros, cons}]
    experiments: list[dict] | None = None  # [{title, description, steps}]
    what_to_observe: list[str] | None = None


# ── Config schemas ──

class ProviderStatus(BaseModel):
    embedding_provider: str
    llm_provider: str
    vector_store_provider: str
    embedding_model: str | None = None
    llm_model: str | None = None

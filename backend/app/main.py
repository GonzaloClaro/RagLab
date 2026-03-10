"""RAG Learning Lab - Backend Application.

Interactive educational platform for understanding Retrieval-Augmented Generation.
This FastAPI application serves the API endpoints for the RAG pipeline stages.
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import init_db

# Import all routers
from app.api.documents import router as documents_router
from app.api.extraction import router as extraction_router
from app.api.preprocessing import router as preprocessing_router
from app.api.chunking import router as chunking_router
from app.api.metadata import router as metadata_router
from app.api.indexing import router as indexing_router
from app.api.retrieval import router as retrieval_router
from app.api.generation import router as generation_router
from app.api.educational import router as educational_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup and shutdown events."""
    # Startup
    settings.ensure_dirs()
    init_db()
    print("✓ RAG Learning Lab backend started")
    print(f"  Upload dir: {settings.upload_dir}")
    print(f"  Embedding provider: {settings.embedding_provider}")
    print(f"  LLM provider: {settings.llm_provider}")
    print(f"  Vector store: {settings.vector_store_provider}")
    yield
    # Shutdown
    print("✓ RAG Learning Lab backend stopped")


app = FastAPI(
    title="RAG Learning Lab",
    description=(
        "Interactive educational API for learning Retrieval-Augmented Generation. "
        "Upload documents, process them through the RAG pipeline, and experiment "
        "with different configurations to understand how each stage works."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

# CORS for local development (React frontend on port 5173)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers
app.include_router(documents_router)
app.include_router(extraction_router)
app.include_router(preprocessing_router)
app.include_router(chunking_router)
app.include_router(metadata_router)
app.include_router(indexing_router)
app.include_router(retrieval_router)
app.include_router(generation_router)
app.include_router(educational_router)


@app.get("/api/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "ok", "service": "RAG Learning Lab"}


@app.get("/api/config/providers")
async def get_providers():
    """Get current provider configuration."""
    return {
        "embedding_provider": settings.embedding_provider,
        "embedding_model": settings.embedding_model,
        "llm_provider": settings.llm_provider,
        "llm_model": settings.llm_model,
        "vector_store_provider": settings.vector_store_provider,
    }

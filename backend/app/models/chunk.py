"""Chunk and IndexState ORM models."""

import uuid
from datetime import datetime, timezone

from sqlalchemy import Column, String, Integer, DateTime, Text, JSON, ForeignKey

from app.database import Base


class Chunk(Base):
    __tablename__ = "chunks"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    document_id = Column(String, ForeignKey("documents.id", ondelete="CASCADE"), nullable=False)
    chunk_index = Column(Integer, nullable=False)
    content = Column(Text, nullable=False)
    start_char = Column(Integer)  # position in processed_text
    end_char = Column(Integer)

    # Metadata
    heading = Column(String, nullable=True)
    section = Column(String, nullable=True)
    page_number = Column(Integer, nullable=True)
    chunk_length = Column(Integer)
    category = Column(String, nullable=True)
    tags = Column(JSON, nullable=True)  # list of strings
    sensitivity = Column(String, default="public")
    custom_metadata = Column(JSON, nullable=True)

    # Chunking config that produced this chunk
    chunking_strategy = Column(String, nullable=True)
    chunking_options = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class IndexState(Base):
    __tablename__ = "index_state"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    document_id = Column(String, ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, unique=True)
    chunks_indexed = Column(Integer, default=0)
    embedding_dimensions = Column(Integer, nullable=True)
    embedding_provider = Column(String, nullable=True)
    index_path = Column(String, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

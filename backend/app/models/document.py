"""Document ORM model."""

import uuid
from datetime import datetime, timezone

from sqlalchemy import Column, String, Integer, DateTime, Text, JSON

from app.database import Base


class Document(Base):
    __tablename__ = "documents"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    filename = Column(String, nullable=False)
    file_type = Column(String, nullable=False)  # pdf, txt, md, docx
    file_size = Column(Integer)  # bytes
    file_path = Column(String, nullable=False)
    uploaded_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    page_count = Column(Integer, nullable=True)
    text_length = Column(Integer, nullable=True)
    raw_text = Column(Text, nullable=True)
    processed_text = Column(Text, nullable=True)
    extraction_options = Column(JSON, nullable=True)
    preprocessing_options = Column(JSON, nullable=True)
    sensitivity = Column(String, default="public")

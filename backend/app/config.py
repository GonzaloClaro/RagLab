"""Application configuration loaded from environment variables."""

import os
from pathlib import Path
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Paths
    upload_dir: str = "./data/uploads"
    database_url: str = "sqlite:///./rag_lab.db"
    faiss_index_dir: str = "./data/indices"

    # Providers
    embedding_provider: str = "mock"  # "mock" | "sentence-transformers"
    embedding_model: str = "all-MiniLM-L6-v2"
    llm_provider: str = "mock"  # "mock" | "ollama"
    llm_model: str = "llama3"
    vector_store_provider: str = "faiss"  # "faiss" | "mock"

    # Ollama (future)
    ollama_base_url: str = "http://localhost:11434"

    # Server
    backend_port: int = 8000
    frontend_port: int = 5173

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"

    def ensure_dirs(self):
        """Create necessary directories if they don't exist."""
        Path(self.upload_dir).mkdir(parents=True, exist_ok=True)
        Path(self.faiss_index_dir).mkdir(parents=True, exist_ok=True)


settings = Settings()

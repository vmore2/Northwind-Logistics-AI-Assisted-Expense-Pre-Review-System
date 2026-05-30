"""Application configuration — reads from environment variables."""

import os
from pathlib import Path
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # ── OpenAI ────────────────────────────────────────────────────────────
    openai_api_key: str = ""
    openai_model: str = "gpt-4o"
    openai_embedding_model: str = "text-embedding-3-small"

    # ── Paths ─────────────────────────────────────────────────────────────
    project_root: Path = Path(__file__).resolve().parents[1]  # app/ -> backend/
    workspace_root: Path = Path(__file__).resolve().parents[2]  # backend/ -> Green Growth/
    data_dir: Path = project_root / "data"
    db_path: Path = data_dir / "northwind.db"
    chroma_dir: Path = data_dir / "chroma"
    upload_dir: Path = data_dir / "uploads"

    # Policies & submissions live at workspace root
    policies_dir: Path = workspace_root / "policies"
    submissions_dir: Path = workspace_root / "submissions"

    # ── Server ────────────────────────────────────────────────────────────
    host: str = "0.0.0.0"
    port: int = 8000
    cors_origins: list[str] = ["http://localhost:3000", "http://localhost:3001"]

    # ── Chunking ──────────────────────────────────────────────────────────
    chunk_size: int = 500       # tokens (approx)
    chunk_overlap: int = 100    # tokens (approx)

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()

# Ensure data directories exist
settings.data_dir.mkdir(parents=True, exist_ok=True)
settings.upload_dir.mkdir(parents=True, exist_ok=True)

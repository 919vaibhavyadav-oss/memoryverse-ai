"""Application configuration loaded from environment / .env."""
from __future__ import annotations

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BACKEND_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    groq_api_key: str = ""
    groq_model: str = "llama-3.3-70b-versatile"

    data_dir: str = "data"
    # Allowed CORS origin(s). Comma-separated, or "*" to allow any (handy for a
    # public demo where the frontend is hosted on a separate domain).
    frontend_origin: str = "http://localhost:5173"
    # Seed sample data on startup if the database is empty (used on cloud deploys
    # so the live URL is never blank).
    auto_seed: bool = False

    # ---- Derived paths ----
    @property
    def data_path(self) -> Path:
        p = BACKEND_DIR / self.data_dir
        p.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def uploads_path(self) -> Path:
        p = self.data_path / "uploads"
        p.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def chroma_path(self) -> Path:
        p = self.data_path / "chroma"
        p.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def sqlite_url(self) -> str:
        return f"sqlite:///{(self.data_path / 'memoryverse.db').as_posix()}"

    @property
    def llm_enabled(self) -> bool:
        return bool(self.groq_api_key and self.groq_api_key != "your_groq_api_key_here")


settings = Settings()

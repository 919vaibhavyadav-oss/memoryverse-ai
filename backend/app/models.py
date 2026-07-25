"""ORM models for MemoryVerse AI."""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import JSON, DateTime, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from .database import Base

# The six canonical categories the system organizes content into.
CATEGORIES = [
    "Projects",
    "Skills",
    "Certifications",
    "Internships",
    "Achievements",
    "Academics",
]


def _uuid() -> str:
    return uuid.uuid4().hex


# Public alias — used to assign an id at construction time (before flush).
new_id = _uuid


def _now() -> datetime:
    return datetime.now(timezone.utc)


class Document(Base):
    __tablename__ = "documents"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=_uuid)

    # Original file — always preserved on disk, never mutated.
    filename: Mapped[str] = mapped_column(String(512))
    stored_path: Mapped[str] = mapped_column(String(1024))
    content_type: Mapped[str] = mapped_column(String(128), default="")
    size_bytes: Mapped[int] = mapped_column(Integer, default=0)
    source_url: Mapped[str | None] = mapped_column(String(1024), nullable=True)

    # Extracted / derived intelligence.
    extracted_text: Mapped[str] = mapped_column(Text, default="")
    category: Mapped[str] = mapped_column(String(64), default="Academics")
    title: Mapped[str] = mapped_column(String(512), default="")
    organization: Mapped[str] = mapped_column(String(512), default="")
    event_date: Mapped[str | None] = mapped_column(String(32), nullable=True)  # ISO yyyy-mm-dd
    summary: Mapped[str] = mapped_column(Text, default="")
    skills: Mapped[list] = mapped_column(JSON, default=list)
    tags: Mapped[list] = mapped_column(JSON, default=list)

    # Full raw LLM output + processing status for transparency/debugging.
    analysis: Mapped[dict] = mapped_column(JSON, default=dict)
    status: Mapped[str] = mapped_column(String(32), default="processed")

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "filename": self.filename,
            "content_type": self.content_type,
            "size_bytes": self.size_bytes,
            "source_url": self.source_url,
            "category": self.category,
            "title": self.title or self.filename,
            "organization": self.organization,
            "event_date": self.event_date,
            "summary": self.summary,
            "skills": self.skills or [],
            "tags": self.tags or [],
            "status": self.status,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "text_preview": (self.extracted_text or "")[:400],
        }

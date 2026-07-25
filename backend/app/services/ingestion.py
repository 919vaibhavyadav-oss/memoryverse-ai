"""Module 1 — AI Data Ingestion pipeline.

Persists the original file untouched, extracts its text, runs categorization,
stores structured metadata and indexes it for semantic search.
"""
from __future__ import annotations

import logging
import re
from html.parser import HTMLParser
from pathlib import Path
from urllib.request import Request, urlopen

from sqlalchemy.orm import Session

from ..config import settings
from ..models import Document, new_id
from . import categorizer, extraction, vectorstore

logger = logging.getLogger("memoryverse.ingestion")


def ingest_file(db: Session, filename: str, data: bytes, content_type: str = "") -> Document:
    doc = Document(id=new_id(), filename=filename, content_type=content_type,
                   size_bytes=len(data))
    ext = Path(filename).suffix.lower()
    stored = settings.uploads_path / f"{doc.id}{ext}"
    stored.write_bytes(data)
    doc.stored_path = str(stored)

    text = extraction.extract_text(stored)
    _apply_analysis(doc, text, source_url=None)
    return _persist(db, doc, text)


def ingest_url(db: Session, url: str, title: str | None = None) -> Document:
    text = _fetch_url_text(url)
    doc = Document(
        id=new_id(),
        filename=title or url,
        content_type="text/url",
        size_bytes=len(text.encode("utf-8")),
        source_url=url,
    )
    # Store a small pointer file so the original link is preserved on disk too.
    stored = settings.uploads_path / f"{doc.id}.url.txt"
    stored.write_text(f"{url}\n\n{text}", encoding="utf-8")
    doc.stored_path = str(stored)

    _apply_analysis(doc, text, source_url=url)
    if title:
        doc.title = title
    return _persist(db, doc, text)


def reprocess(db: Session, doc: Document) -> Document:
    """Re-run analysis + indexing for an existing document (e.g. after key added)."""
    text = doc.extracted_text or extraction.extract_text(Path(doc.stored_path))
    _apply_analysis(doc, text, source_url=doc.source_url)
    return _persist(db, doc, text)


def delete(db: Session, doc: Document) -> None:
    vectorstore.remove_document(doc.id)
    try:
        Path(doc.stored_path).unlink(missing_ok=True)
    except Exception as exc:  # pragma: no cover
        logger.warning("Could not delete file for %s: %s", doc.id, exc)
    db.delete(doc)
    db.commit()


# --------------------------- internals ---------------------------

def _apply_analysis(doc: Document, text: str, source_url: str | None) -> None:
    analysis = categorizer.analyze(doc.filename, text, source_url=source_url)
    doc.extracted_text = text
    doc.category = analysis["category"]
    doc.title = analysis["title"]
    doc.organization = analysis["organization"]
    doc.event_date = analysis["event_date"]
    doc.summary = analysis["summary"]
    doc.skills = analysis["skills"]
    doc.tags = analysis["tags"]
    doc.analysis = analysis
    doc.status = "processed"


def _persist(db: Session, doc: Document, text: str) -> Document:
    db.add(doc)
    db.commit()
    db.refresh(doc)
    vectorstore.index_document(
        doc.id, title=doc.title, category=doc.category,
        summary=doc.summary, skills=doc.skills, text=text,
    )
    return doc


class _TextExtractor(HTMLParser):
    def __init__(self):
        super().__init__()
        self._skip = False
        self.parts: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "noscript"):
            self._skip = True

    def handle_endtag(self, tag):
        if tag in ("script", "style", "noscript"):
            self._skip = False

    def handle_data(self, data):
        if not self._skip and data.strip():
            self.parts.append(data.strip())


def _fetch_url_text(url: str) -> str:
    try:
        req = Request(url, headers={"User-Agent": "MemoryVerse/1.0"})
        with urlopen(req, timeout=15) as resp:  # noqa: S310 - user-supplied portfolio URL
            raw = resp.read(1_500_000).decode("utf-8", errors="ignore")
    except Exception as exc:
        logger.warning("URL fetch failed for %s: %s", url, exc)
        return f"Portfolio link: {url}"
    parser = _TextExtractor()
    try:
        parser.feed(raw)
    except Exception:
        pass
    text = re.sub(r"\s+", " ", " ".join(parser.parts)).strip()
    return f"Portfolio link: {url}\n\n{text[:8000]}"

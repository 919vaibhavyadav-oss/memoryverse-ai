"""Document listing, retrieval, original-file download and stats."""
from __future__ import annotations

from collections import Counter
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import settings
from ..database import get_db
from ..models import CATEGORIES, Document
from ..services import ingestion

router = APIRouter(prefix="/api", tags=["documents"])


@router.get("/documents")
def list_documents(
    category: str | None = Query(default=None),
    db: Session = Depends(get_db),
):
    stmt = select(Document).order_by(Document.created_at.desc())
    if category:
        stmt = stmt.where(Document.category == category)
    docs = db.execute(stmt).scalars().all()
    return [d.to_dict() for d in docs]


@router.get("/documents/{doc_id}")
def get_document(doc_id: str, db: Session = Depends(get_db)):
    doc = db.get(Document, doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    data = doc.to_dict()
    data["analysis"] = doc.analysis
    data["extracted_text"] = doc.extracted_text
    return data


@router.get("/documents/{doc_id}/file")
def download_original(doc_id: str, db: Session = Depends(get_db)):
    """Serve the original, unmodified file — preserving format is a core promise."""
    doc = db.get(Document, doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    path = Path(doc.stored_path)
    if not path.exists():
        raise HTTPException(status_code=410, detail="Original file is no longer available.")
    return FileResponse(path, filename=doc.filename, media_type=doc.content_type or None)


@router.delete("/documents/{doc_id}")
def delete_document(doc_id: str, db: Session = Depends(get_db)):
    doc = db.get(Document, doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    ingestion.delete(db, doc)
    return {"ok": True, "deleted": doc_id}


@router.post("/documents/reprocess")
def reprocess_all(db: Session = Depends(get_db)):
    """Re-run AI analysis on every stored document (useful after adding a key)."""
    docs = db.execute(select(Document)).scalars().all()
    for doc in docs:
        ingestion.reprocess(db, doc)
    return {"ok": True, "reprocessed": len(docs)}


@router.get("/stats")
def stats(db: Session = Depends(get_db)):
    docs = db.execute(select(Document)).scalars().all()
    by_category = {c: 0 for c in CATEGORIES}
    skill_counter: Counter = Counter()
    for d in docs:
        by_category[d.category] = by_category.get(d.category, 0) + 1
        for s in (d.skills or []):
            skill_counter[s] += 1
    return {
        "total_documents": len(docs),
        "by_category": by_category,
        "total_skills": len(skill_counter),
        "top_skills": [{"skill": k, "count": v} for k, v in skill_counter.most_common(15)],
        "llm_enabled": settings.llm_enabled,
    }

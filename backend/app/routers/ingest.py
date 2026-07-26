"""Ingestion endpoints — file upload and URL/portfolio links."""
from __future__ import annotations

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from ..database import get_db
from ..schemas import UrlIngestRequest
from ..services import ingestion

router = APIRouter(prefix="/api/ingest", tags=["ingest"])

MAX_BYTES = 25 * 1024 * 1024  # 25 MB per file


@router.post("/file")
async def ingest_file(file: UploadFile = File(...), db: Session = Depends(get_db)):
    data = await file.read()
    if not data:
        raise HTTPException(status_code=400, detail="Empty file.")
    if len(data) > MAX_BYTES:
        raise HTTPException(status_code=413, detail="File exceeds 25 MB limit.")
    doc = ingestion.ingest_file(db, file.filename or "upload", data, file.content_type or "")
    return doc.to_dict()


@router.post("/url")
def ingest_url(payload: UrlIngestRequest, db: Session = Depends(get_db)):
    url = payload.url.strip()
    if not url.lower().startswith(("http://", "https://")):
        raise HTTPException(status_code=400, detail="Provide a valid http(s) URL.")
    docs = ingestion.ingest_url(db, url, payload.title)
    if not docs:
        raise HTTPException(status_code=422, detail="Couldn't import anything from that link.")
    return {"documents": [d.to_dict() for d in docs], "count": len(docs)}

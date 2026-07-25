"""Digital journey timeline endpoint."""
from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Document
from ..services import timeline as timeline_service

router = APIRouter(prefix="/api", tags=["timeline"])


@router.get("/timeline")
def timeline(db: Session = Depends(get_db)):
    docs = db.execute(select(Document)).scalars().all()
    return {"events": timeline_service.build_timeline(docs)}

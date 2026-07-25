"""Knowledge-graph (relationship engine) endpoint."""
from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Document
from ..services import relationships

router = APIRouter(prefix="/api", tags=["graph"])


@router.get("/graph")
def graph(db: Session = Depends(get_db)):
    docs = db.execute(select(Document)).scalars().all()
    return relationships.build_graph(docs)

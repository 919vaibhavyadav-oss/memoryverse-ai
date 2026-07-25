"""Smart natural-language retrieval endpoint."""
from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..database import get_db
from ..schemas import SearchRequest
from ..services import retrieval

router = APIRouter(prefix="/api", tags=["search"])


@router.post("/search")
def search(payload: SearchRequest, db: Session = Depends(get_db)):
    query = payload.query.strip()
    if not query:
        return {"query": "", "answer": "Ask me something about your journey.",
                "detected_category": None, "results": []}
    result = retrieval.smart_search(db, query, top_k=payload.top_k)
    return {
        "query": result["query"],
        "answer": result["answer"],
        "detected_category": result["detected_category"],
        "results": [
            {
                "document": r["document"].to_dict(),
                "score": r["score"],
                "snippet": r["snippet"],
            }
            for r in result["results"]
        ],
    }

"""Module 4 — Digital Journey Timeline.

Turns dated documents into a chronologically ordered growth timeline.
"""
from __future__ import annotations

from ..models import Document


def build_timeline(documents: list[Document]) -> list[dict]:
    events = []
    for d in documents:
        date = d.event_date
        year = date[:4] if date else "Undated"
        events.append({
            "id": d.id,
            "date": date,
            "year": year,
            "title": d.title or d.filename,
            "category": d.category,
            "organization": d.organization or "",
            "summary": d.summary or "",
            "skills": d.skills or [],
        })

    # Sort newest first, with undated items last.
    def sort_key(e):
        return (0, e["date"]) if e["date"] else (1, "")

    events.sort(key=sort_key, reverse=True)
    # Push undated (which sort as ("",) ) to the very end regardless of order above.
    dated = [e for e in events if e["date"]]
    undated = [e for e in events if not e["date"]]
    dated.sort(key=lambda e: e["date"], reverse=True)
    return dated + undated

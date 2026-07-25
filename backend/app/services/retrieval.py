"""Module 5 — Smart Retrieval System.

Natural-language search that combines semantic vector search with category-intent
detection, then synthesizes a short natural answer with Groq (RAG). Always returns
the original documents so files stay accessible in their original format.
"""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import Document
from .llm import chat_text
from .vectorstore import search as vector_search

_CATEGORY_INTENT = {
    "Certifications": ["certificate", "certification", "certified", "credential", "cert"],
    "Projects": ["project", "projects", "portfolio", "built", "app", "application"],
    "Internships": ["internship", "internships", "intern", "offer letter", "training"],
    "Achievements": ["achievement", "award", "awards", "hackathon", "won", "winner", "prize"],
    "Academics": ["academic", "academics", "marksheet", "transcript", "grade", "gpa", "cgpa", "degree", "semester"],
    "Skills": ["skill", "skills", "technology", "technologies"],
}


def detect_category(query: str) -> str | None:
    q = query.lower()
    best, best_hits = None, 0
    for cat, kws in _CATEGORY_INTENT.items():
        hits = sum(1 for kw in kws if kw in q)
        if hits > best_hits:
            best, best_hits = cat, hits
    return best


def _is_resume_query(query: str) -> bool:
    q = query.lower()
    return "resume" in q or "cv" in q or "curriculum vitae" in q


def _wants_latest(query: str) -> bool:
    q = query.lower()
    return any(w in q for w in ["latest", "recent", "newest", "most recent", "last"])


def smart_search(db: Session, query: str, top_k: int = 6) -> dict:
    category = detect_category(query)
    semantic = vector_search(query, top_k=top_k)
    score_by_id = {r["doc_id"]: r for r in semantic}

    ordered_ids: list[str] = [r["doc_id"] for r in semantic]

    # Broaden with category / resume / latest intents so "show all my X" works.
    all_docs = db.execute(select(Document)).scalars().all()
    by_id = {d.id: d for d in all_docs}

    def add(ids: list[str]):
        for i in ids:
            if i not in ordered_ids:
                ordered_ids.append(i)

    if _is_resume_query(query):
        resume_ids = [d.id for d in all_docs
                      if "resume" in (d.title or "").lower()
                      or "resume" in (d.filename or "").lower()
                      or "cv" in [t.lower() for t in (d.tags or [])]]
        ordered_ids = resume_ids + [i for i in ordered_ids if i not in resume_ids]
    elif category:
        cat_ids = [d.id for d in all_docs if d.category == category]
        # Category docs first (ranked by semantic score if present), then the rest.
        cat_ids.sort(key=lambda i: score_by_id.get(i, {}).get("score", 0), reverse=True)
        ordered_ids = cat_ids + [i for i in ordered_ids if i not in cat_ids]

    if _wants_latest(query):
        ordered_ids.sort(key=lambda i: by_id[i].event_date or by_id[i].created_at.isoformat()
                         if i in by_id else "", reverse=True)

    results = []
    for doc_id in ordered_ids[:top_k]:
        doc = by_id.get(doc_id)
        if not doc:
            continue
        meta = score_by_id.get(doc_id, {})
        results.append({
            "document": doc,
            "score": meta.get("score", 0.5),
            "snippet": meta.get("snippet") or doc.summary or (doc.extracted_text or "")[:200],
        })

    answer = _synthesize_answer(query, results, category)
    return {"query": query, "answer": answer, "detected_category": category, "results": results}


def _synthesize_answer(query: str, results: list[dict], category: str | None) -> str:
    if not results:
        return "I couldn't find anything matching that yet. Try uploading more documents."

    context = "\n".join(
        f"- [{r['document'].category}] {r['document'].title} "
        f"({r['document'].event_date or 'n/a'}) — {r['document'].summary or r['snippet']}"
        for r in results
    )
    system = (
        "You are the retrieval assistant of a personal digital-identity system. "
        "Answer the user's question about their own portfolio using ONLY the provided items. "
        "Be concise (2-4 sentences), warm, and reference specific items. Do not invent facts."
    )
    user = f"User asked: \"{query}\"\n\nMatching items from their portfolio:\n{context}\n\nWrite the answer."
    text = chat_text(system, user)
    if text:
        return text

    # Deterministic fallback answer (used only when Groq is unavailable).
    n = len(results)
    if category:  # category names are already plural (e.g. "Certifications")
        head = f"Found {n} {category.lower()} matching \"{query}\":"
    else:
        head = f"Found {n} item{'s' if n != 1 else ''} matching \"{query}\":"
    lines = [f"• {r['document'].title}" + (f" ({r['document'].event_date[:4]})"
             if r['document'].event_date else "") for r in results]
    return head + "\n" + "\n".join(lines)

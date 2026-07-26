"""MemoryVerse AI — FastAPI application entrypoint."""
from __future__ import annotations

import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import settings
from .database import init_db
from .routers import documents, graph, ingest, search, timeline

logging.basicConfig(level=logging.INFO)

app = FastAPI(
    title="MemoryVerse AI",
    description="An AI-powered Digital Identity System that understands a student's journey.",
    version="1.0.0",
)

if settings.frontend_origin.strip() == "*":
    # Public-demo mode: allow any origin. Credentials must be off with "*".
    _cors = dict(allow_origins=["*"], allow_credentials=False)
else:
    _origins = [o.strip() for o in settings.frontend_origin.split(",") if o.strip()]
    _origins += ["http://localhost:5173", "http://127.0.0.1:5173"]
    _cors = dict(allow_origins=_origins, allow_credentials=True)

app.add_middleware(
    CORSMiddleware,
    allow_methods=["*"],
    allow_headers=["*"],
    **_cors,
)

app.include_router(ingest.router)
app.include_router(documents.router)
app.include_router(search.router)
app.include_router(graph.router)
app.include_router(timeline.router)

# Ensure tables exist as soon as the app module is imported (works under both
# uvicorn and TestClient, regardless of lifespan handling).
init_db()

# On cloud deploys with ephemeral storage, seed sample data so the live URL is
# never empty. Controlled by AUTO_SEED; safe to leave off locally.
if settings.auto_seed:
    try:
        from .database import SessionLocal
        from .sample_data import seed_if_empty

        _db = SessionLocal()
        try:
            added = seed_if_empty(_db)
            if added:
                logging.getLogger("memoryverse").info("Auto-seeded %d sample documents.", added)
        finally:
            _db.close()
    except Exception as exc:  # never let seeding break startup
        logging.getLogger("memoryverse").warning("Auto-seed skipped: %s", exc)


@app.get("/api/health")
def health() -> dict:
    return {
        "status": "ok",
        "llm_enabled": settings.llm_enabled,
        "model": settings.groq_model if settings.llm_enabled else None,
    }

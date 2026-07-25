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

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_origin, "http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(ingest.router)
app.include_router(documents.router)
app.include_router(search.router)
app.include_router(graph.router)
app.include_router(timeline.router)

# Ensure tables exist as soon as the app module is imported (works under both
# uvicorn and TestClient, regardless of lifespan handling).
init_db()


@app.get("/api/health")
def health() -> dict:
    return {
        "status": "ok",
        "llm_enabled": settings.llm_enabled,
        "model": settings.groq_model if settings.llm_enabled else None,
    }

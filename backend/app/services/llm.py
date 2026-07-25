"""Thin wrapper around the Groq chat API with graceful degradation.

If no GROQ_API_KEY is configured the app still runs — callers fall back to
deterministic heuristics — so the demo never hard-fails.
"""
from __future__ import annotations

import json
import logging

from ..config import settings

logger = logging.getLogger("memoryverse.llm")

_client = None


def _get_client():
    global _client
    if _client is None:
        from groq import Groq

        _client = Groq(api_key=settings.groq_api_key)
    return _client


def llm_available() -> bool:
    return settings.llm_enabled


def chat_json(system: str, user: str, *, temperature: float = 0.2) -> dict | None:
    """Call Groq and parse a JSON object response. Returns None on any failure."""
    if not settings.llm_enabled:
        return None
    try:
        client = _get_client()
        resp = client.chat.completions.create(
            model=settings.groq_model,
            temperature=temperature,
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        )
        content = resp.choices[0].message.content or "{}"
        return json.loads(content)
    except Exception as exc:  # pragma: no cover - network/runtime dependent
        logger.warning("Groq JSON call failed, falling back to heuristics: %s", exc)
        return None


def chat_text(system: str, user: str, *, temperature: float = 0.3) -> str | None:
    """Call Groq for a free-text response. Returns None on any failure."""
    if not settings.llm_enabled:
        return None
    try:
        client = _get_client()
        resp = client.chat.completions.create(
            model=settings.groq_model,
            temperature=temperature,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        )
        return (resp.choices[0].message.content or "").strip()
    except Exception as exc:  # pragma: no cover - network/runtime dependent
        logger.warning("Groq text call failed: %s", exc)
        return None

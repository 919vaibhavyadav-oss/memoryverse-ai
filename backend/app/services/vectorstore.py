"""Local semantic index — a self-contained TF-IDF vector store (pure NumPy).

This is the RAG retrieval layer. Documents are chunked, vectorized into an
L2-normalized TF-IDF vector space, and queried by cosine similarity. It needs
no API key, no model download and no native build tools, so semantic search
works fully offline on any machine.

The public interface (index_document / remove_document / search) is intentionally
identical to a Chroma/FAISS-style store, so the embedder can later be swapped for
a neural model without touching the rest of the app.
"""
from __future__ import annotations

import json
import math
import re
import threading

import numpy as np

from ..config import settings

_STORE_PATH = settings.data_path / "vector_store.json"
_lock = threading.RLock()

# Records: each is one searchable chunk.
_records: list[dict] = []           # {id, doc_id, title, category, text}
_loaded = False

# Cached model (rebuilt lazily when the corpus changes).
_dirty = True
_vocab: dict[str, int] = {}
_idf: np.ndarray | None = None
_matrix: np.ndarray | None = None   # shape (n_chunks, vocab)

_STOPWORDS = {
    "the", "a", "an", "and", "or", "of", "to", "in", "on", "for", "with", "at",
    "by", "is", "are", "was", "were", "be", "as", "this", "that", "it", "from",
    "i", "my", "me", "we", "our", "you", "your", "he", "she", "they", "them",
    "has", "have", "had", "will", "would", "can", "could", "s", "t",
}

_TOKEN_RE = re.compile(r"[a-z0-9][a-z0-9+.#/_-]*")


def _tokenize(text: str) -> list[str]:
    toks = _TOKEN_RE.findall((text or "").lower())
    return [t for t in toks if len(t) > 1 and t not in _STOPWORDS]


def _chunk(text: str, size: int = 900, overlap: int = 150) -> list[str]:
    text = (text or "").strip()
    if not text:
        return []
    chunks, start = [], 0
    while start < len(text):
        chunks.append(text[start:start + size])
        start += size - overlap
    return chunks


# ------------------------- persistence -------------------------

def _load() -> None:
    global _records, _loaded
    if _loaded:
        return
    if _STORE_PATH.exists():
        try:
            _records = json.loads(_STORE_PATH.read_text(encoding="utf-8"))
        except Exception:
            _records = []
    _loaded = True


def _save() -> None:
    _STORE_PATH.write_text(json.dumps(_records, ensure_ascii=False), encoding="utf-8")


# ------------------------- model build -------------------------

def _rebuild() -> None:
    """(Re)compute vocabulary, IDF and the TF-IDF matrix for the whole corpus."""
    global _vocab, _idf, _matrix, _dirty
    n = len(_records)
    if n == 0:
        _vocab, _idf, _matrix, _dirty = {}, None, None, False
        return

    doc_tokens = [_tokenize(r["text"]) for r in _records]

    # Vocabulary + document frequency.
    df: dict[str, int] = {}
    for toks in doc_tokens:
        for term in set(toks):
            df[term] = df.get(term, 0) + 1
    _vocab = {term: i for i, term in enumerate(sorted(df))}
    v = len(_vocab)

    idf = np.zeros(v, dtype=np.float32)
    for term, i in _vocab.items():
        idf[i] = math.log((1 + n) / (1 + df[term])) + 1.0
    _idf = idf

    matrix = np.zeros((n, v), dtype=np.float32)
    for row, toks in enumerate(doc_tokens):
        if not toks:
            continue
        counts: dict[int, int] = {}
        for term in toks:
            j = _vocab.get(term)
            if j is not None:
                counts[j] = counts.get(j, 0) + 1
        for j, c in counts.items():
            matrix[row, j] = (1.0 + math.log(c)) * idf[j]
    # L2 normalize rows so cosine similarity == dot product.
    norms = np.linalg.norm(matrix, axis=1, keepdims=True)
    norms[norms == 0] = 1.0
    _matrix = matrix / norms
    _dirty = False


def _vectorize_query(query: str) -> np.ndarray | None:
    if not _vocab or _idf is None:
        return None
    vec = np.zeros(len(_vocab), dtype=np.float32)
    counts: dict[int, int] = {}
    for term in _tokenize(query):
        j = _vocab.get(term)
        if j is not None:
            counts[j] = counts.get(j, 0) + 1
    if not counts:
        return None
    for j, c in counts.items():
        vec[j] = (1.0 + math.log(c)) * _idf[j]
    norm = np.linalg.norm(vec)
    return vec / norm if norm else None


# ------------------------- public API -------------------------

def index_document(doc_id: str, *, title: str, category: str, summary: str,
                   skills: list[str], text: str) -> None:
    """(Re)index a document as one or more searchable chunks."""
    global _dirty
    with _lock:
        _load()
        _records[:] = [r for r in _records if r["doc_id"] != doc_id]

        # A synthesized header chunk carries the Groq-normalized metadata, so
        # metadata-style queries ("show my python certificate") match even when
        # the raw file has little extractable text.
        header = (f"Title: {title}. Category: {category}. "
                  f"Skills: {', '.join(skills)}. Summary: {summary}")
        pieces = [header] + _chunk(text)
        for i, piece in enumerate(pieces):
            if piece.strip():
                _records.append({"id": f"{doc_id}:{i}", "doc_id": doc_id,
                                 "title": title, "category": category, "text": piece})
        _dirty = True
        _save()


def remove_document(doc_id: str) -> None:
    global _dirty
    with _lock:
        _load()
        before = len(_records)
        _records[:] = [r for r in _records if r["doc_id"] != doc_id]
        if len(_records) != before:
            _dirty = True
            _save()


def search(query: str, top_k: int = 6) -> list[dict]:
    """Return best-matching document ids with a cosine-similarity score + snippet."""
    with _lock:
        _load()
        if not _records:
            return []
        if _dirty or _matrix is None:
            _rebuild()
        qvec = _vectorize_query(query)
        if qvec is None or _matrix is None:
            return []
        sims = _matrix @ qvec  # cosine similarity (all rows unit-norm)

        best: dict[str, dict] = {}
        for idx in np.argsort(-sims)[: top_k * 6]:
            score = float(sims[idx])
            if score <= 0:
                continue
            rec = _records[idx]
            doc_id = rec["doc_id"]
            if doc_id not in best or score > best[doc_id]["score"]:
                best[doc_id] = {"doc_id": doc_id, "score": round(score, 4),
                                "snippet": rec["text"][:300]}
        ranked = sorted(best.values(), key=lambda x: x["score"], reverse=True)
        return ranked[:top_k]

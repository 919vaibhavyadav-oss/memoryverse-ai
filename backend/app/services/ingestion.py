"""Module 1 — AI Data Ingestion pipeline.

Persists the original file untouched, extracts its text, runs categorization,
stores structured metadata and indexes it for semantic search.
"""
from __future__ import annotations

import base64
import json
import logging
import re
from html.parser import HTMLParser
from pathlib import Path
from urllib.request import Request, urlopen

from sqlalchemy.orm import Session

from ..config import settings
from ..models import Document, new_id
from . import categorizer, extraction, vectorstore

logger = logging.getLogger("memoryverse.ingestion")


def ingest_file(db: Session, filename: str, data: bytes, content_type: str = "") -> Document:
    doc = Document(id=new_id(), filename=filename, content_type=content_type,
                   size_bytes=len(data))
    ext = Path(filename).suffix.lower()
    stored = settings.uploads_path / f"{doc.id}{ext}"
    stored.write_bytes(data)
    doc.stored_path = str(stored)

    text = extraction.extract_text(stored)
    _apply_analysis(doc, text, source_url=None)
    return _persist(db, doc, text)


def ingest_url(db: Session, url: str, title: str | None = None) -> list[Document]:
    """Ingest a link. GitHub profile/repo URLs are handled specially (via the
    GitHub API); any other URL becomes a single portfolio document.

    Returns a list because a GitHub profile expands into one Project per repo.
    """
    gh = _parse_github(url)
    if gh:
        docs = _ingest_github(db, gh, url)
        if docs:
            return docs
        # fall through to generic if GitHub API gave us nothing

    text = _fetch_url_text(url)
    doc = _ingest_text(db, filename=title or url, text=text, source_url=url,
                       content_type="text/url")
    if title:
        doc.title = title
        db.commit()
    return [doc]


def _ingest_text(db: Session, *, filename: str, text: str, source_url: str,
                 content_type: str = "text/url", fallback_date: str | None = None) -> Document:
    """Create a document from already-fetched text (a link has no binary file)."""
    doc = Document(
        id=new_id(),
        filename=filename,
        content_type=content_type,
        size_bytes=len(text.encode("utf-8")),
        source_url=source_url,
    )
    stored = settings.uploads_path / f"{doc.id}.url.txt"
    stored.write_text(f"{source_url}\n\n{text}", encoding="utf-8")
    doc.stored_path = str(stored)

    _apply_analysis(doc, text, source_url=source_url)
    if not doc.event_date and fallback_date:
        doc.event_date = fallback_date
    return _persist(db, doc, text)


def reprocess(db: Session, doc: Document) -> Document:
    """Re-run analysis + indexing for an existing document (e.g. after key added)."""
    text = doc.extracted_text or extraction.extract_text(Path(doc.stored_path))
    _apply_analysis(doc, text, source_url=doc.source_url)
    return _persist(db, doc, text)


def delete(db: Session, doc: Document) -> None:
    vectorstore.remove_document(doc.id)
    try:
        Path(doc.stored_path).unlink(missing_ok=True)
    except Exception as exc:  # pragma: no cover
        logger.warning("Could not delete file for %s: %s", doc.id, exc)
    db.delete(doc)
    db.commit()


# --------------------------- internals ---------------------------

def _apply_analysis(doc: Document, text: str, source_url: str | None) -> None:
    analysis = categorizer.analyze(doc.filename, text, source_url=source_url)
    doc.extracted_text = text
    doc.category = analysis["category"]
    doc.title = analysis["title"]
    doc.organization = analysis["organization"]
    doc.event_date = analysis["event_date"]
    doc.summary = analysis["summary"]
    doc.skills = analysis["skills"]
    doc.tags = analysis["tags"]
    doc.analysis = analysis
    doc.status = "processed"


def _persist(db: Session, doc: Document, text: str) -> Document:
    db.add(doc)
    db.commit()
    db.refresh(doc)
    vectorstore.index_document(
        doc.id, title=doc.title, category=doc.category,
        summary=doc.summary, skills=doc.skills, text=text,
    )
    return doc


class _TextExtractor(HTMLParser):
    def __init__(self):
        super().__init__()
        self._skip = False
        self.parts: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "noscript"):
            self._skip = True

    def handle_endtag(self, tag):
        if tag in ("script", "style", "noscript"):
            self._skip = False

    def handle_data(self, data):
        if not self._skip and data.strip():
            self.parts.append(data.strip())


def _fetch_url_text(url: str) -> str:
    try:
        req = Request(url, headers={"User-Agent": "MemoryVerse/1.0"})
        with urlopen(req, timeout=15) as resp:  # noqa: S310 - user-supplied portfolio URL
            raw = resp.read(1_500_000).decode("utf-8", errors="ignore")
    except Exception as exc:
        logger.warning("URL fetch failed for %s: %s", url, exc)
        return f"Portfolio link: {url}"
    parser = _TextExtractor()
    try:
        parser.feed(raw)
    except Exception:
        pass
    text = re.sub(r"\s+", " ", " ".join(parser.parts)).strip()
    return f"Portfolio link: {url}\n\n{text[:8000]}"


# --------------------------- GitHub ingestion ---------------------------
# Paste a repo URL  -> one Project (README + languages + topics).
# Paste a profile   -> every public repo imported as its own Project.

# github.com paths that are NOT usernames.
_GITHUB_RESERVED = {
    "orgs", "topics", "about", "features", "marketplace", "explore", "sponsors",
    "settings", "notifications", "pulls", "issues", "login", "join", "new",
    "search", "trending", "collections", "events", "apps", "customer-stories",
}
_MAX_PROFILE_REPOS = 12


def _parse_github(url: str) -> dict | None:
    m = re.match(r"https?://(?:www\.)?github\.com/([^/\s?#]+)(?:/([^/\s?#]+))?",
                 url.strip(), re.I)
    if not m:
        return None
    user = m.group(1)
    repo = m.group(2)
    if user.lower() in _GITHUB_RESERVED:
        return None
    if repo:
        return {"type": "repo", "user": user, "repo": repo[:-4] if repo.endswith(".git") else repo}
    return {"type": "profile", "user": user}


def _gh_api(path: str):
    try:
        req = Request(
            "https://api.github.com" + path,
            headers={"User-Agent": "MemoryVerse/1.0", "Accept": "application/vnd.github+json"},
        )
        with urlopen(req, timeout=15) as resp:  # noqa: S310
            return json.loads(resp.read().decode("utf-8", errors="ignore"))
    except Exception as exc:
        logger.warning("GitHub API %s failed: %s", path, exc)
        return None


def _gh_readme(user: str, repo: str) -> str:
    data = _gh_api(f"/repos/{user}/{repo}/readme")
    if isinstance(data, dict) and data.get("content"):
        try:
            return base64.b64decode(data["content"]).decode("utf-8", errors="ignore")
        except Exception:
            return ""
    return ""


def _gh_date(iso: str | None) -> str | None:
    if iso and re.match(r"\d{4}-\d{2}-\d{2}", iso):
        return iso[:10]
    return None


def _repo_text(repo: dict, *, include_readme: bool = False) -> str:
    parts = [f"GitHub Project: {repo.get('name', '')}"]
    if repo.get("description"):
        parts.append(repo["description"])
    if repo.get("language"):
        parts.append(f"Primary language: {repo['language']}")
    topics = repo.get("topics") or []
    if topics:
        parts.append("Topics: " + ", ".join(topics))
    if repo.get("stargazers_count"):
        parts.append(f"Stars: {repo['stargazers_count']}")
    parts.append(f"Repository: {repo.get('html_url', '')}")
    if repo.get("created_at"):
        parts.append(f"Created: {repo['created_at'][:10]}")
    if include_readme:
        owner = (repo.get("owner") or {}).get("login")
        name = repo.get("name")
        if owner and name:
            readme = _gh_readme(owner, name)
            if readme:
                parts.append("\nREADME:\n" + readme[:5000])
    return "\n".join(parts)


def _ingest_github(db: Session, gh: dict, url: str) -> list[Document]:
    if gh["type"] == "repo":
        repo = _gh_api(f"/repos/{gh['user']}/{gh['repo']}")
        if not isinstance(repo, dict) or repo.get("message"):
            return []
        text = _repo_text(repo, include_readme=True)
        return [_ingest_text(
            db, filename=repo.get("name") or gh["repo"], text=text,
            source_url=repo.get("html_url", url), content_type="text/github",
            fallback_date=_gh_date(repo.get("created_at")),
        )]

    # Profile: import public repos (skip forks), best/most-recent first.
    repos = _gh_api(f"/users/{gh['user']}/repos?sort=pushed&per_page=100")
    if not isinstance(repos, list):
        return []
    repos = [r for r in repos if isinstance(r, dict) and not r.get("fork")]
    repos.sort(key=lambda r: (r.get("stargazers_count", 0), r.get("pushed_at", "")),
               reverse=True)
    docs: list[Document] = []
    for repo in repos[:_MAX_PROFILE_REPOS]:
        text = _repo_text(repo, include_readme=False)
        docs.append(_ingest_text(
            db, filename=repo.get("name") or "repo", text=text,
            source_url=repo.get("html_url", url), content_type="text/github",
            fallback_date=_gh_date(repo.get("created_at")),
        ))
    return docs

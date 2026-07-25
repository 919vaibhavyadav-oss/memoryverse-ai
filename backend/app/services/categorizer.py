"""Module 2 — Intelligent Categorization.

Classifies each document into one of the six canonical categories and extracts
structured metadata (title, organization, date, skills, summary). Uses Groq when
available and falls back to deterministic heuristics otherwise.
"""
from __future__ import annotations

import re
from datetime import datetime

from ..models import CATEGORIES
from .llm import chat_json

# A compact skills vocabulary used by the heuristic fallback extractor.
SKILL_VOCAB = [
    "Python", "Java", "JavaScript", "TypeScript", "C++", "C#", "Go", "Rust", "SQL",
    "HTML", "CSS", "React", "Angular", "Vue", "Node.js", "Django", "Flask", "FastAPI",
    "Spring", "Machine Learning", "Deep Learning", "Data Science", "Data Analysis",
    "NLP", "Computer Vision", "TensorFlow", "PyTorch", "Keras", "Scikit-learn",
    "Pandas", "NumPy", "Matplotlib", "Power BI", "Tableau", "Excel", "Docker",
    "Kubernetes", "AWS", "Azure", "GCP", "Git", "Linux", "MongoDB", "PostgreSQL",
    "MySQL", "Redis", "REST API", "GraphQL", "Figma", "UI/UX", "Android", "iOS",
    "Flutter", "Cybersecurity", "Blockchain", "DevOps", "Cloud Computing",
    "Statistics", "Leadership", "Communication", "Project Management", "Agile",
]

_CATEGORY_HINTS = {
    "Certifications": ["certificate", "certification", "certified", "credential", "course completion"],
    "Internships": ["internship", "intern", "trainee", "letter of", "offer letter"],
    "Projects": ["project", "repository", "github", "app", "system", "prototype", "built"],
    "Achievements": ["award", "winner", "hackathon", "achievement", "rank", "medal", "scholarship"],
    "Academics": ["marksheet", "transcript", "semester", "gpa", "cgpa", "degree", "grade", "university", "college"],
    "Resume": ["resume", "curriculum vitae", "cv"],
}

_SYSTEM = (
    "You are an expert career-portfolio analyst for a digital identity system. "
    "You read a student's document and extract structured facts. "
    "Always answer with a single JSON object and nothing else."
)

# Precompiled word-boundary matchers so e.g. "Java" does not match "JavaScript"
# and "Go" does not match "Google". Boundary chars are computed per-skill so a
# trailing period ("...CSS.") still matches, while "node.js" matches as a unit.
def _skill_pattern(skill: str) -> re.Pattern:
    s = skill.lower()
    # Boundary chars = alphanumerics plus symbols that attach to a token
    # (e.g. + # . / -). Spaces are NOT boundaries, so multi-word skills like
    # "machine learning" still match when surrounded by whitespace.
    extras = "".join(sorted({c for c in s if not c.isalnum() and not c.isspace()}))
    cls = "a-z0-9" + re.escape(extras)
    return re.compile(rf"(?<![{cls}]){re.escape(s)}(?![{cls}])")


_SKILL_PATTERNS = [(skill, _skill_pattern(skill)) for skill in SKILL_VOCAB]


def _find_skills(blob: str) -> list[str]:
    return [skill for skill, pat in _SKILL_PATTERNS if pat.search(blob)][:10]


def _prompt(filename: str, text: str, source_url: str | None) -> str:
    cats = ", ".join(CATEGORIES)
    body = (text or "")[:6000]
    src = f"\nSource URL: {source_url}" if source_url else ""
    return f"""Classify and analyze the following student document.

Filename: {filename}{src}
--- CONTENT START ---
{body}
--- CONTENT END ---

Return JSON with exactly these keys:
{{
  "category": one of [{cats}],
  "title": short human title of this document (e.g. "Python for Data Science Certificate"),
  "organization": issuing body / company / institution / "" if unknown,
  "event_date": the most relevant date as "YYYY-MM-DD" (use YYYY-01-01 if only a year is known, or null),
  "summary": one or two sentence plain-English summary of what this document represents,
  "skills": array of concrete skills/technologies evidenced (max 10, canonical names),
  "tags": array of 2-5 short keyword tags
}}

Pick the single best category. A resume should be categorized under "Academics" only if
it is purely academic; otherwise choose the category that best fits its dominant content."""


def analyze(filename: str, text: str, source_url: str | None = None) -> dict:
    data = chat_json(_SYSTEM, _prompt(filename, text, source_url))
    if data:
        return _normalize(data, filename, text)
    return _heuristic(filename, text)


def _normalize(data: dict, filename: str, text: str) -> dict:
    category = str(data.get("category", "")).strip().title()
    if category not in CATEGORIES:
        category = _heuristic_category(filename, text)
    skills = [str(s).strip() for s in (data.get("skills") or []) if str(s).strip()][:10]
    tags = [str(t).strip() for t in (data.get("tags") or []) if str(t).strip()][:6]
    return {
        "category": category,
        "title": str(data.get("title") or filename).strip()[:400],
        "organization": str(data.get("organization") or "").strip()[:400],
        "event_date": _clean_date(data.get("event_date")) or _guess_date(text),
        "summary": str(data.get("summary") or "").strip(),
        "skills": skills,
        "tags": tags,
        "engine": "groq",
    }


# ----------------------- Heuristic fallback -----------------------

def _heuristic(filename: str, text: str) -> dict:
    blob = f"{filename}\n{text}".lower()
    category = _heuristic_category(filename, text)
    skills = _find_skills(blob)
    title = re.sub(r"[_\-]+", " ", filename.rsplit(".", 1)[0]).strip().title()
    return {
        "category": category,
        "title": title[:400],
        "organization": _guess_org(text),
        "event_date": _guess_date(text),
        "summary": (text.strip()[:200] + "…") if text.strip() else f"{category} document: {title}.",
        "skills": skills,
        "tags": skills[:4],
        "engine": "heuristic",
    }


def _heuristic_category(filename: str, text: str) -> str:
    blob = f"{filename}\n{text}".lower()
    scores = {c: 0 for c in CATEGORIES}
    for cat, hints in _CATEGORY_HINTS.items():
        target = "Academics" if cat == "Resume" else cat
        for h in hints:
            if h in blob:
                scores[target] = scores.get(target, 0) + 1
    best = max(scores, key=scores.get)
    return best if scores[best] > 0 else "Academics"


def _guess_org(text: str) -> str:
    for kw in ["Coursera", "Udemy", "edX", "Google", "Microsoft", "IBM", "AWS",
               "Infosys", "TCS", "Wipro", "NPTEL", "HackerRank", "LinkedIn"]:
        if kw.lower() in (text or "").lower():
            return kw
    return ""


def _clean_date(value) -> str | None:
    if not value:
        return None
    m = re.search(r"(\d{4})-(\d{2})-(\d{2})", str(value))
    if m:
        return m.group(0)
    m = re.search(r"(19|20)\d{2}", str(value))
    return f"{m.group(0)}-01-01" if m else None


def _guess_date(text: str) -> str | None:
    if not text:
        return None
    m = re.search(r"\b(20[0-3]\d|19\d\d)\b", text)
    if not m:
        return None
    year = int(m.group(0))
    if 1980 <= year <= datetime.now().year + 1:
        return f"{year}-01-01"
    return None

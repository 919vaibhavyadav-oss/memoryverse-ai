"""Module 3 — Relationship Engine.

Builds a knowledge graph connecting documents, skills and organizations, then
uses Groq to surface higher-order insights and career-path suggestions
(Certification -> Skill -> Project -> Internship -> Career Path).
"""
from __future__ import annotations

from collections import Counter, defaultdict

from ..models import Document
from .llm import chat_text


def _skill_key(skill: str) -> str:
    return "skill:" + skill.strip().lower()


def _org_key(org: str) -> str:
    return "org:" + org.strip().lower()


def build_graph(documents: list[Document]) -> dict:
    nodes: dict[str, dict] = {}
    edges: list[dict] = []
    skill_docs: dict[str, set[str]] = defaultdict(set)

    def add_node(node_id: str, label: str, ntype: str, category: str | None = None):
        if node_id not in nodes:
            nodes[node_id] = {"id": node_id, "label": label, "type": ntype,
                              "category": category, "size": 1}
        else:
            nodes[node_id]["size"] += 1

    for doc in documents:
        doc_node = f"doc:{doc.id}"
        add_node(doc_node, doc.title or doc.filename, "document", doc.category)

        # category grouping node
        cat_node = f"cat:{doc.category}"
        add_node(cat_node, doc.category, "category", doc.category)
        edges.append({"source": doc_node, "target": cat_node, "relation": "belongs_to"})

        for skill in (doc.skills or []):
            sk = _skill_key(skill)
            add_node(sk, skill, "skill")
            edges.append({"source": doc_node, "target": sk, "relation": _skill_relation(doc.category)})
            skill_docs[sk].add(doc.id)

        if doc.organization:
            org = _org_key(doc.organization)
            add_node(org, doc.organization, "organization")
            edges.append({"source": doc_node, "target": org, "relation": "associated_with"})

    # Skill node size reflects how many documents share it (connection strength).
    for sk, docs in skill_docs.items():
        if sk in nodes:
            nodes[sk]["size"] = len(docs)

    insights, careers = _insights(documents, skill_docs)
    return {
        "nodes": list(nodes.values()),
        "edges": edges,
        "insights": insights,
        "career_paths": careers,
    }


def _skill_relation(category: str) -> str:
    return {
        "Certifications": "certifies",
        "Projects": "applies",
        "Internships": "practiced",
        "Achievements": "recognized_for",
        "Academics": "studied",
        "Skills": "lists",
    }.get(category, "demonstrates")


def _insights(documents: list[Document], skill_docs: dict[str, set[str]]) -> tuple[list[str], list[str]]:
    llm = _llm_insights(documents)
    if llm:
        return llm
    return _heuristic_insights(documents, skill_docs)


def _profile_digest(documents: list[Document]) -> str:
    by_cat: dict[str, list[str]] = defaultdict(list)
    skills = Counter()
    orgs = Counter()
    for d in documents:
        label = d.title or d.filename
        if d.event_date:
            label += f" ({d.event_date[:4]})"
        by_cat[d.category].append(label)
        for s in (d.skills or []):
            skills[s] += 1
        if d.organization:
            orgs[d.organization] += 1

    lines = []
    for cat, items in by_cat.items():
        lines.append(f"{cat}: " + "; ".join(items[:12]))
    lines.append("Top skills: " + ", ".join(f"{k}({v})" for k, v in skills.most_common(12)))
    if orgs:
        lines.append("Organizations: " + ", ".join(f"{k}" for k, _ in orgs.most_common(8)))
    return "\n".join(lines)


def _llm_insights(documents: list[Document]) -> tuple[list[str], list[str]] | None:
    if not documents:
        return None
    digest = _profile_digest(documents)
    system = (
        "You are a career mentor analyzing a student's digital portfolio. "
        "Find real, specific connections between their certifications, skills, "
        "projects, internships and achievements. Be concrete and reference actual items."
    )
    user = f"""Here is the student's portfolio:

{digest}

Write:
1. INSIGHTS: 3-5 bullet points, each a specific connection across their journey, e.g.
   how a certification feeds a project, or how a skill recurs across internship + projects.
2. CAREERS: 2-3 realistic career paths this portfolio points toward, each one line with a short reason.

Format exactly:
INSIGHTS:
- ...
CAREERS:
- ..."""
    text = chat_text(system, user)
    if not text:
        return None
    return _parse_sections(text)


def _parse_sections(text: str) -> tuple[list[str], list[str]]:
    insights, careers = [], []
    bucket = None
    for raw in text.splitlines():
        line = raw.strip()
        upper = line.upper()
        if upper.startswith("INSIGHT"):
            bucket = insights
            continue
        if upper.startswith("CAREER"):
            bucket = careers
            continue
        if line.startswith(("-", "*", "•")) and bucket is not None:
            bucket.append(line.lstrip("-*• ").strip())
    return insights[:6], careers[:4]


def _heuristic_insights(documents: list[Document],
                        skill_docs: dict[str, set[str]]) -> tuple[list[str], list[str]]:
    by_id = {d.id: d for d in documents}
    insights: list[str] = []

    # Skills that bridge multiple document categories are the real "connections".
    bridges = []
    for sk, ids in skill_docs.items():
        cats = {by_id[i].category for i in ids if i in by_id}
        if len(ids) >= 2 and len(cats) >= 2:
            name = sk.split(":", 1)[1].title()
            bridges.append((len(ids), name, cats))
    bridges.sort(reverse=True)
    for count, name, cats in bridges[:4]:
        insights.append(
            f"{name} connects {count} items across your {' + '.join(sorted(cats))} — a core strength."
        )

    counts = Counter(d.category for d in documents)
    if counts.get("Internships") and counts.get("Projects"):
        insights.append("Your internship experience is reinforced by hands-on projects using overlapping skills.")
    if not insights:
        insights.append("Upload a few certificates, projects and internship letters to reveal connections.")

    top_skills = Counter()
    for d in documents:
        for s in (d.skills or []):
            top_skills[s] += 1
    careers = _career_from_skills([s for s, _ in top_skills.most_common(8)])
    return insights, careers


def _career_from_skills(skills: list[str]) -> list[str]:
    s = {x.lower() for x in skills}
    out = []
    if s & {"machine learning", "deep learning", "nlp", "data science", "pytorch", "tensorflow"}:
        out.append("AI / Machine Learning Engineer — strong ML and data foundations.")
    if s & {"python", "pandas", "sql", "power bi", "tableau", "statistics"}:
        out.append("Data Analyst / Data Scientist — analytics and data tooling.")
    if s & {"react", "javascript", "typescript", "node.js", "html", "css"}:
        out.append("Full-Stack / Frontend Developer — web engineering skills.")
    if s & {"aws", "docker", "kubernetes", "devops", "linux"}:
        out.append("Cloud / DevOps Engineer — infrastructure and deployment skills.")
    return out or ["Software Engineer — a solid, broad technical base."]

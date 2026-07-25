"""Pydantic response/request schemas."""
from __future__ import annotations

from pydantic import BaseModel


class UrlIngestRequest(BaseModel):
    url: str
    title: str | None = None


class SearchRequest(BaseModel):
    query: str
    top_k: int = 6


class DocumentOut(BaseModel):
    id: str
    filename: str
    content_type: str
    size_bytes: int
    source_url: str | None = None
    category: str
    title: str
    organization: str
    event_date: str | None = None
    summary: str
    skills: list[str]
    tags: list[str]
    status: str
    created_at: str | None = None
    text_preview: str


class SearchResultItem(BaseModel):
    document: DocumentOut
    score: float
    snippet: str


class SearchResponse(BaseModel):
    query: str
    answer: str
    detected_category: str | None = None
    results: list[SearchResultItem]


class GraphNode(BaseModel):
    id: str
    label: str
    type: str  # document | skill | organization | category
    category: str | None = None
    size: int = 1


class GraphEdge(BaseModel):
    source: str
    target: str
    relation: str


class GraphResponse(BaseModel):
    nodes: list[GraphNode]
    edges: list[GraphEdge]
    insights: list[str]
    career_paths: list[str]


class TimelineEvent(BaseModel):
    id: str
    date: str | None
    year: str
    title: str
    category: str
    organization: str
    summary: str
    skills: list[str]


class TimelineResponse(BaseModel):
    events: list[TimelineEvent]


class StatsResponse(BaseModel):
    total_documents: int
    by_category: dict[str, int]
    total_skills: int
    top_skills: list[dict]
    llm_enabled: bool

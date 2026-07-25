# MemoryVerse AI — Architecture & AI Workflow

This document describes how MemoryVerse AI turns a pile of unstructured student
documents into an intelligent, queryable digital identity.

---

## 1. System Architecture

```mermaid
flowchart LR
    subgraph FE["React + TypeScript (Vite)"]
        direction TB
        D[Dashboard]
        U[Upload]
        L[Library]
        G[Knowledge Graph]
        T[Timeline]
        S[Smart Search]
    end

    subgraph BE["FastAPI Backend"]
        direction TB
        R1[/ingest/]
        R2[/documents/]
        R3[/search/]
        R4[/graph/]
        R5[/timeline/]
    end

    subgraph SVC["Service Layer"]
        direction TB
        ING[Ingestion]
        EXT[Extraction]
        CAT[Categorizer]
        REL[Relationships]
        TML[Timeline]
        RET[Retrieval / RAG]
        VS[Vector Store]
        LLM[Groq LLM wrapper]
    end

    subgraph DATA["Persistence"]
        direction TB
        SQL[(SQLite)]
        VEC[(TF-IDF index)]
        FS[(Original files)]
    end

    FE <--> BE
    R1 --> ING --> EXT
    ING --> CAT --> LLM
    ING --> FS
    ING --> VS
    CAT --> SQL
    R3 --> RET --> VS
    RET --> LLM
    R4 --> REL --> LLM
    REL --> SQL
    R5 --> TML --> SQL
    VS --- VEC
```

---

## 2. Ingestion & Categorization Pipeline (Modules 1 & 2)

What happens the moment a file is dropped:

```mermaid
sequenceDiagram
    participant User
    participant API as FastAPI
    participant EXT as Extraction
    participant CAT as Categorizer
    participant LLM as Groq
    participant VS as Vector Store
    participant DB as SQLite / Disk

    User->>API: POST /api/ingest/file
    API->>DB: save ORIGINAL file (untouched)
    API->>EXT: extract text (PDF/DOCX/img/OCR)
    EXT-->>API: raw text
    API->>CAT: analyze(filename, text)
    CAT->>LLM: classify + extract JSON
    alt Groq available
        LLM-->>CAT: {category, title, org, date, skills, summary}
    else no key / failure
        CAT->>CAT: heuristic fallback (rules + skill regex)
    end
    CAT-->>API: structured metadata
    API->>DB: store metadata row
    API->>VS: index chunks (header + body)
    API-->>User: organized document card
```

**Key guarantees**
- The **original file is never modified** and is always downloadable via `/api/documents/{id}/file`.
- A synthesized *header chunk* (`title · category · skills · summary`) is indexed alongside the raw text, so even image-only files remain retrievable by their extracted metadata.
- Every step degrades gracefully — a file that can't be parsed is still stored and indexed on its filename.

---

## 3. Retrieval-Augmented Generation (Module 5)

```mermaid
flowchart TD
    Q["Natural-language query<br/>e.g. 'show my AI projects'"] --> INTENT{Detect intent}
    INTENT -->|category keyword| CAT["Category filter<br/>(Projects/Certs/…)"]
    INTENT -->|'resume' / 'latest'| SPECIAL["Special handlers<br/>(resume lookup, recency sort)"]
    Q --> EMB["Vectorize query<br/>(TF-IDF)"]
    EMB --> SIM["Cosine similarity<br/>over chunk vectors"]
    SIM --> MERGE["Merge + rank<br/>(semantic ⊕ intent)"]
    CAT --> MERGE
    SPECIAL --> MERGE
    MERGE --> TOPK["Top-K documents"]
    TOPK --> GEN["Groq: synthesize answer<br/>from retrieved context"]
    GEN --> OUT["Answer + original files"]
    TOPK --> OUT
```

Retrieval blends three signals so both *"find something about X"* (semantic) and
*"show all my X"* (metadata/intent) queries work well, then Groq writes a concise,
grounded answer over only the retrieved items (no hallucinated facts). Without a
key, a deterministic template answer is returned instead.

---

## 4. Relationship Engine — Knowledge Graph (Module 3)

The graph is assembled from extracted entities:

```mermaid
flowchart LR
    Cert["🎓 Certification"] -->|certifies| Skill["⚡ Skill"]
    Skill -->|applied in| Proj["🛠️ Project"]
    Proj -->|practiced during| Intern["💼 Internship"]
    Intern -->|leads toward| Career["🎯 Career Path"]
    Skill -.shared across.-> Cert
    Skill -.shared across.-> Intern
```

- **Nodes:** documents (coloured by category), skills, organizations, and category hubs.
- **Edges:** each document links to its skills and organization; **shared skills become the bridges** that connect a certification, a project and an internship.
- **AI insights:** Groq analyses the whole portfolio digest to describe concrete connections and suggest realistic career paths. A heuristic fallback derives the same from skills that bridge multiple categories.
- **Layout:** a custom Fruchterman–Reingold force-directed simulation rendered as interactive SVG (draggable nodes, neighbour highlighting) — no external graph library.

---

## 5. Data Model

```mermaid
erDiagram
    DOCUMENT {
        string id PK
        string filename
        string stored_path
        string category
        string title
        string organization
        string event_date
        text   summary
        json   skills
        json   tags
        json   analysis
        text   extracted_text
        datetime created_at
    }
```

A single rich `Document` row powers every view; the knowledge graph and timeline
are **derived** from these rows at request time, and the TF-IDF index is kept in a
separate on-disk vector store keyed by `doc_id`.

---

## 6. Design Principles

1. **Preserve originals, add intelligence on top** — never mutate user files.
2. **Never hard-fail** — Groq is an enhancement, not a hard dependency.
3. **Runs anywhere** — no compiled dependencies, no model downloads, offline-capable.
4. **Swappable AI** — the vector store and LLM wrapper are isolated behind small
   interfaces, so the TF-IDF embedder or Groq model can be replaced independently.

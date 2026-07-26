<div align="center">

# 🧠 MemoryVerse AI

### An AI-Powered Digital Identity System

*Not another cloud drive. A system that **understands** a student's journey — and makes every achievement instantly findable.*

**“I never have to search through folders again.”**

### 🌐 [**Live Demo →**](https://memoryverse-ai-five.vercel.app)

<sub>*(hosted free — the first load may take ~50s while the backend wakes from sleep)*</sub>

</div>

---

## The Problem

Every student builds a digital footprint — certificates, resumes, project reports, internship letters, portfolios, achievements. But it all ends up **scattered** across folders, emails, drives and devices. Storage platforms can *save* files; they can't *understand* them.

MemoryVerse AI transforms that fragmented pile into a **structured, searchable, intelligent knowledge repository** — while preserving every original file in its original format.

## What it does

Upload anything from your academic & professional life. MemoryVerse AI reads it, understands it, files it under the right category, connects it to everything related, plots it on your journey timeline, and lets you retrieve it by simply *asking*.

| Module | What it delivers |
| --- | --- |
| **1 · AI Data Ingestion** | Drop PDFs, DOCX, images or text files, or paste links. Paste a **GitHub repo** to import it as a Project, or your **GitHub profile** to pull in *every* repo at once (via the GitHub API — README, languages & topics become skills). Text is extracted (OCR fallback for scans); originals are stored untouched. |
| **2 · Intelligent Categorization** | Every item is auto-classified into **Projects · Skills · Certifications · Internships · Achievements · Academics** with extracted title, organization, date and skills — no manual sorting. |
| **3 · Relationship Engine** | A knowledge graph connects documents ↔ skills ↔ organizations, surfacing chains like **Certification → Skill → Project → Internship → Career Path**, plus AI insights and suggested careers. |
| **4 · Digital Journey Timeline** | A visual, year-by-year timeline of your growth — from first certificate to latest achievement. |
| **5 · Smart Retrieval** | Ask in plain English — *“show my AI projects”*, *“show all my certificates”*, *“my latest resume”* — and get an instant answer plus the original files. |

## How the AI works

MemoryVerse AI is a **RAG (Retrieval-Augmented Generation)** system combining classic IR with LLM reasoning:

- **NLP + LLM reasoning (Groq):** categorization, structured metadata extraction, relationship insights, career mapping, and natural-language answer synthesis — powered by `llama-3.3-70b-versatile` via the [Groq API](https://groq.com).
- **Embeddings + Semantic Search:** documents are chunked and vectorized into a **TF-IDF vector space**, queried by **cosine similarity** — a self-contained vector store that needs no API key or model download and runs fully offline.
- **Knowledge Mapping:** a graph is built from the extracted entities, revealing the connections that define a person's growth.
- **Graceful degradation:** no Groq key? The system still runs end-to-end using deterministic heuristics (keyword + word-boundary skill extraction, rule-based categorization, template answers). **The demo never hard-fails.**

> 💡 *Why TF-IDF instead of a neural embedding model?* It keeps the project **dependency-free of C-extensions and multi-GB models**, so it installs and runs on any machine (including Windows / Python 3.13) in seconds. The vector-store interface is intentionally identical to Chroma/FAISS, so it can be swapped for a neural embedder without touching the rest of the app.

## Architecture

```mermaid
flowchart TD
    subgraph Client["🖥️ React + TypeScript Frontend"]
        UI["Dashboard · Upload · Library<br/>Knowledge Graph · Timeline · Smart Search"]
    end

    subgraph API["⚙️ FastAPI Backend"]
        ING["Module 1<br/>Ingestion"]
        CAT["Module 2<br/>Categorizer"]
        REL["Module 3<br/>Relationship Engine"]
        TL["Module 4<br/>Timeline"]
        RET["Module 5<br/>Smart Retrieval (RAG)"]
    end

    subgraph AI["🧠 AI Layer"]
        GROQ["Groq LLM<br/>llama-3.3-70b<br/>(reasoning / NLP)"]
        VEC["TF-IDF Vector Store<br/>(embeddings + cosine search)"]
    end

    subgraph Store["💾 Storage"]
        FILES["Original Files<br/>(preserved)"]
        DB["SQLite<br/>(metadata + graph)"]
    end

    UI -->|upload / query| API
    ING --> CAT
    CAT -->|categorize + extract| GROQ
    ING --> FILES
    CAT --> DB
    ING --> VEC
    REL --> GROQ
    REL --> DB
    RET --> VEC
    RET --> GROQ
    RET --> DB
    TL --> DB
    API -->|JSON| UI
```

See [`docs/architecture.md`](docs/architecture.md) for the full data-flow and retrieval-pipeline diagrams, [`docs/thought-process.md`](docs/thought-process.md) for the design rationale, and [`docs/REVIEWER_NOTES.md`](docs/REVIEWER_NOTES.md) for a reviewer's evaluation guide (how to test + where each AI/ML technique lives).

## Tech Stack

| Layer | Technology |
| --- | --- |
| Frontend | React 18, TypeScript, Vite, hand-crafted CSS (custom SVG force-directed knowledge graph — zero graph libraries) |
| Backend | FastAPI, SQLAlchemy (SQLite), Uvicorn |
| AI / NLP | Groq (`llama-3.3-70b-versatile`), TF-IDF vector search (NumPy), RAG |
| Parsing | pypdf, python-docx, Pillow + pytesseract (optional OCR) |

---

## 🚀 Quick Start

### Prerequisites
- **Python 3.10+** and **Node.js 18+**
- *(Optional but recommended)* a free **Groq API key** → https://console.groq.com/keys

### 1 · Backend

```bash
cd backend
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
# source .venv/bin/activate

pip install -r requirements.txt
cp .env.example .env          # then paste your GROQ_API_KEY into .env (optional)

uvicorn app.main:app --port 8000
```

Backend runs at **http://localhost:8000** (interactive API docs at `/docs`).

### 2 · Frontend

```bash
cd frontend
npm install
npm run dev
```

App runs at **http://localhost:5173** (the dev server proxies `/api` to the backend).

### 3 · (Optional) Load sample data

Instantly populate a realistic student journey to explore every feature:

```bash
cd backend
python seed_sample_data.py --reset
```

> **No Groq key?** Everything still works in **Heuristic mode** (shown in the sidebar). Add a key to `.env` and restart the backend for smarter AI. To re-analyze existing documents after adding a key: `POST /api/documents/reprocess`.

> **Windows shortcut:** double-click **`Open MemoryVerse.bat`** to launch both servers and open the app in your browser automatically.

---

## 🌐 Deploy a public URL (optional)

Put MemoryVerse online for free — **Render** (backend) + **Vercel** (frontend) — so anyone
can visit without cloning. The repo already includes a [`render.yaml`](render.yaml) blueprint,
[`frontend/vercel.json`](frontend/vercel.json), env-based CORS and startup auto-seed.

👉 Full step-by-step: **[DEPLOY.md](DEPLOY.md)**

---

## Project Structure

```
memoryverse AI/
├── backend/
│   ├── app/
│   │   ├── main.py             # FastAPI app + routes wiring
│   │   ├── config.py           # env-based settings
│   │   ├── models.py           # SQLAlchemy models + 6 categories
│   │   ├── database.py         # SQLite engine/session
│   │   ├── routers/            # ingest · documents · search · graph · timeline
│   │   └── services/
│   │       ├── ingestion.py    # Module 1 — pipeline orchestration
│   │       ├── extraction.py   #            PDF/DOCX/image/text → text
│   │       ├── categorizer.py  # Module 2 — LLM + heuristic classification
│   │       ├── relationships.py# Module 3 — knowledge graph + insights
│   │       ├── timeline.py     # Module 4 — chronological journey
│   │       ├── retrieval.py    # Module 5 — RAG semantic search
│   │       ├── vectorstore.py  #            TF-IDF vector store
│   │       └── llm.py          #            Groq client wrapper
│   ├── seed_sample_data.py     # demo data loader
│   └── requirements.txt
├── frontend/
│   └── src/
│       ├── pages/              # Dashboard · Upload · Library · Graph · Timeline · Search
│       ├── components/         # DocumentCard · KnowledgeGraph (SVG force layout)
│       ├── api.ts · types.ts · lib.ts · App.tsx · styles.css
├── docs/
│   ├── architecture.md         # AI workflow / architecture diagrams
│   └── thought-process.md      # design rationale & decisions
└── README.md
```

## API Reference (selected)

| Method | Endpoint | Purpose |
| --- | --- | --- |
| `POST` | `/api/ingest/file` | Upload & auto-organize a file |
| `POST` | `/api/ingest/url` | Ingest a portfolio / GitHub link |
| `GET` | `/api/documents` | List documents (optional `?category=`) |
| `GET` | `/api/documents/{id}/file` | **Download the original file** |
| `POST` | `/api/search` | Natural-language RAG search |
| `GET` | `/api/graph` | Knowledge graph + insights + careers |
| `GET` | `/api/timeline` | Chronological journey |
| `GET` | `/api/stats` | Category counts + top skills |

## How it maps to the evaluation criteria

- **AI organization, categorization & retrieval (40%)** — automatic 6-category classification, metadata extraction, semantic + intent-aware retrieval, original-file preservation.
- **AI/ML techniques (25%)** — RAG, TF-IDF embeddings, cosine semantic search, LLM-based NLP, knowledge-graph mapping.
- **Innovation, usefulness & UX (20%)** — interactive knowledge graph, growth timeline, natural-language search, works offline with graceful degradation.
- **Clarity of explanation & architecture (15%)** — this README, architecture diagrams, and a documented thought-process sheet.

---

<div align="center">
<sub>Built for the AI-Powered Digital Identity System challenge · MemoryVerse AI</sub>
</div>

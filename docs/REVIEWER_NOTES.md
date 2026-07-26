# MemoryVerse AI — Reviewer Notes

A short guide to evaluate this submission quickly and find the evidence behind each
scoring criterion. **MemoryVerse AI** is an AI-powered Digital Identity System that turns
a student's scattered documents (certificates, projects, resumes, internship letters,
portfolios) into a structured, connected, instantly-searchable journey — while preserving
every original file.

> The defining moment: search **"show my AI projects"** and get an instant, sourced answer —
> *"I never have to search through folders again."*

---

## ⏱️ Evaluate in 2 minutes

**Option A — Live URL** (if provided in the submission): just open it. It's pre-seeded, so
every feature is populated. *(Free-tier backend may take ~50s to wake on the first hit.)*

**Option B — Run locally**
```bash
# Backend
cd backend && python -m venv .venv && .venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env         # optional: paste a free GROQ_API_KEY for full AI
uvicorn app.main:app --port 8000

# Frontend (new terminal)
cd frontend && npm install && npm run dev

# Load the sample journey (new terminal)
cd backend && python seed_sample_data.py --reset
```
Open **http://localhost:5173**. *(Windows: double-click `Open MemoryVerse.bat` to do all of the above.)*

> **No API key needed to evaluate.** With no `GROQ_API_KEY`, the app runs end-to-end in
> **Heuristic mode** (rule-based). Add a key for full LLM quality — the sidebar shows which
> mode is active. Nothing hard-fails either way.

## 🎬 90-second guided demo

1. **Dashboard** — the journey at a glance: category counts, top skills, a hero **"Ask anything"** bar.
2. **Smart Search** → type *"show my AI projects"* → instant natural-language answer **+ the source documents** (openable in original format).
3. **Knowledge Graph** — hover a skill node (e.g. *Python*): its connections across certifications, projects and the internship light up. Read the **AI Insights** and **suggested career paths**.
4. **Journey** — the 2023 → 2026 growth timeline.
5. **Add Documents** — drop a file and watch it get **auto-categorized, dated, and skill-tagged** live.

---

## ✅ Answers to the 3 Key Questions

| Question | Answer | Where |
| --- | --- | --- |
| **Intelligent organization** — auto-organize with no manual sorting? | Yes. Every upload is classified into 6 categories with title/org/date/skills extracted automatically. | [`categorizer.py`](../backend/app/services/categorizer.py), [`ingestion.py`](../backend/app/services/ingestion.py) |
| **Knowledge connections** — connect skills, projects, certs, internships? | Yes. A knowledge graph links documents ↔ skills ↔ orgs; shared skills bridge certs→projects→internships; the LLM surfaces the higher-order chains + career paths. | [`relationships.py`](../backend/app/services/relationships.py) |
| **Instant retrieval** — get anything without folder-digging? | Yes. Natural-language RAG search with intent detection returns a grounded answer + the original files. | [`retrieval.py`](../backend/app/services/retrieval.py) |

## 🔎 "What reviewers might look for" — exactly where it is

| Technique | How it's implemented | File |
| --- | --- | --- |
| **NLP** | LLM reads each document and extracts structured facts (category, title, org, date, skills, summary) via Groq JSON mode; heuristic NLP fallback with word-boundary skill extraction. | [`categorizer.py`](../backend/app/services/categorizer.py) |
| **RAG** | Retrieve top-K chunks by semantic similarity, then Groq synthesizes a grounded answer over *only* the retrieved context (no hallucinated facts). | [`retrieval.py`](../backend/app/services/retrieval.py) |
| **Embeddings** | Documents are chunked and embedded into an L2-normalized **TF-IDF vector space**. | [`vectorstore.py`](../backend/app/services/vectorstore.py) |
| **Vector database** | A self-contained, persisted vector store with a Chroma/FAISS-style interface (`index_document` / `search`). | [`vectorstore.py`](../backend/app/services/vectorstore.py) |
| **Semantic search** | **Cosine similarity** over the vector space, deduped to the best chunk per document, blended with category-intent detection. | [`vectorstore.py`](../backend/app/services/vectorstore.py), [`retrieval.py`](../backend/app/services/retrieval.py) |
| **Knowledge mapping** | Entity graph (documents, skills, organizations, categories) rendered as an interactive force-directed graph; LLM-generated relationship insights + career paths. | [`relationships.py`](../backend/app/services/relationships.py), [`KnowledgeGraph.tsx`](../frontend/src/components/KnowledgeGraph.tsx) |

## 📊 Mapping to the evaluation criteria

**AI organization, categorization & retrieval — 40%**
- Zero-manual-sort categorization into Projects / Skills / Certifications / Internships / Achievements / Academics, with structured metadata extraction.
- Retrieval blends **semantic search** + **category-intent** + special handlers (*"latest"*, *"resume"*), returning a grounded answer **and** the original files (`GET /api/documents/{id}/file` serves the untouched upload).

**Use of AI/ML techniques — 25%**
- RAG · TF-IDF embeddings · cosine semantic search · LLM-based NLP · knowledge-graph mapping (table above). The vector-store interface is deliberately swappable for a neural embedder.

**Innovation, usefulness & UX — 20%**
- Interactive knowledge graph, growth timeline, natural-language search, and a polished "AI-glass" UI. Works **offline** and **degrades gracefully** (no key required to demo). Live backend **auto-seeds** so a public URL is never empty.

**Clarity of explanation, architecture & thought process — 15%**
- [`README.md`](../README.md), architecture diagrams in [`architecture.md`](architecture.md), design rationale in [`thought-process.md`](thought-process.md), and this document.

---

## 🏗️ Architecture at a glance

```
React + TS (Vite)  ──▶  FastAPI  ──▶  { Groq LLM (reasoning/NLP) , TF-IDF vector store (semantic search) }
                                  └─▶  SQLite (metadata + graph) + original files on disk
```
Full diagrams: [architecture.md](architecture.md).

## 💡 Design decisions worth noting

- **Preserve originals, add intelligence on top** — user files are never mutated; always downloadable.
- **Groq for reasoning + a self-contained vector store** — Groq has no embeddings endpoint, and neural-embedding libraries (chromadb/fastembed) require a C++ compiler that many machines (incl. Windows/Py 3.13) lack. A **pure-NumPy TF-IDF store** keeps the project **installable anywhere with no build tools and no model downloads**, fully offline. Groq normalizes each document's skills/summary into the indexed text, which lifts retrieval quality; the store is swappable for a neural embedder behind the same interface.
- **Graceful degradation** — every AI call has a deterministic fallback, so the system never hard-fails during evaluation.

## ⚠️ Known limitations (by design)
- TF-IDF is lexical, not neural (mitigated by LLM skill/summary normalization; documented as swappable).
- URL ingestion is a best-effort HTML-to-text fetch, not a full crawler.
- OCR for scanned images is optional (needs the Tesseract binary); otherwise files index on filename/metadata.
- Free-tier cloud backend cold-starts (~50s) and uses ephemeral storage (auto-seed keeps the demo populated).

## 🗂️ Repo map
```
backend/app/services/   ingestion · extraction · categorizer · relationships · timeline · retrieval · vectorstore · llm
backend/app/routers/    ingest · documents · search · graph · timeline
frontend/src/pages/     Dashboard · Search · Library · Graph · Timeline · Upload
frontend/src/components/ KnowledgeGraph (custom SVG) · DocumentCard
docs/                   architecture.md · thought-process.md · REVIEWER_NOTES.md
render.yaml · DEPLOY.md  free-tier deployment (Render + Vercel)
```

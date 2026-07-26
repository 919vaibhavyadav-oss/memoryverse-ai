# Deploying MemoryVerse AI (free public URL)

Two free services: **Render** hosts the FastAPI backend, **Vercel** hosts the React
frontend. Total time ≈ 10–15 minutes. Everything you need is already in the repo.

```
 Browser ──▶ Vercel (frontend, static)  ──API calls──▶  Render (FastAPI backend) ──▶ Groq
```

---

## Part 1 — Backend on Render

1. Create a free account at **https://render.com** and connect your GitHub.
2. Click **New +  →  Blueprint**.
3. Select the **`memoryverse-ai`** repo. Render reads [`render.yaml`](render.yaml) and
   shows one service: `memoryverse-backend`.
4. When prompted, paste your **`GROQ_API_KEY`** (from https://console.groq.com/keys).
   *(It's marked `sync: false`, so it lives only in Render — never in git.)*
5. Click **Apply / Create**. First build takes ~3–5 min.
6. When it's live, copy the URL — e.g. **`https://memoryverse-backend.onrender.com`**.
   Open `<that-url>/api/health` — you should see `{"status":"ok","llm_enabled":true,...}`.

> Free tier notes: the service **sleeps after ~15 min idle** and takes ~50s to wake on
> the next request. Hit the URL once ~1 minute before demoing. Storage is ephemeral, so
> uploads reset on restart — `AUTO_SEED=true` re-loads the sample journey automatically.

## Part 2 — Frontend on Vercel

1. Create a free account at **https://vercel.com** and connect your GitHub.
2. Click **Add New…  →  Project**, import the **`memoryverse-ai`** repo.
3. Set **Root Directory** to **`frontend`** (click *Edit* next to it). Vercel auto-detects
   Vite; keep the default build settings ([`frontend/vercel.json`](frontend/vercel.json) supplies them).
4. Expand **Environment Variables** and add:
   | Name | Value |
   | --- | --- |
   | `VITE_API_BASE` | your Render backend URL, e.g. `https://memoryverse-backend.onrender.com` |
5. Click **Deploy**. In ~1 min you get a public URL like
   **`https://memoryverse-ai.vercel.app`** — that's your live app. 🎉

## Part 3 — Verify

- Open the Vercel URL. The dashboard should load with the sample journey.
- The sidebar should read **“Groq · llama-3.3-70b-versatile”** (not “Heuristic mode”).
- Try Smart Search → *“show my AI projects”*.

If the sidebar says “Heuristic mode”, the backend didn't get the Groq key — re-check the
`GROQ_API_KEY` value in Render → the service → **Environment**, then **Manual Deploy → Clear
build cache & deploy**.

If data calls fail (empty dashboard / network errors), `VITE_API_BASE` is wrong or missing
in Vercel — fix it and **Redeploy** (Vite bakes env vars in at build time).

---

## Updating after code changes
Both platforms auto-redeploy on every `git push` to `main`. Just push and they rebuild.

## Alternatives
- **Netlify** works exactly like Vercel for the frontend (set base dir `frontend`,
  build `npm run build`, publish `dist`, env `VITE_API_BASE`).
- **Railway / Fly.io** can replace Render for the backend (same start command:
  `uvicorn app.main:app --host 0.0.0.0 --port $PORT`).

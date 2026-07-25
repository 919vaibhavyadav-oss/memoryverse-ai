import { useEffect, useState } from "react";
import { api } from "../api";
import type { SearchResponse } from "../types";
import { DocumentCard } from "../components/DocumentCard";

const SUGGESTIONS = [
  "Show all my certificates",
  "Show my AI projects",
  "Show internship documents",
  "Show my latest resume",
  "What Python work have I done?",
  "My achievements and awards",
];

export function Search({
  toast,
  seed,
}: {
  toast: (msg: string, err?: boolean) => void;
  seed?: string;
}) {
  const [query, setQuery] = useState(seed ?? "");
  const [res, setRes] = useState<SearchResponse | null>(null);
  const [busy, setBusy] = useState(false);

  // Auto-run a query passed from the dashboard hero.
  useEffect(() => {
    if (seed && seed.trim()) run(seed.trim());
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  async function run(q?: string) {
    const text = (q ?? query).trim();
    if (!text) return;
    setQuery(text);
    setBusy(true);
    try {
      const r = await api.search(text);
      setRes(r);
    } catch (e: any) {
      toast(`Search failed (${e.message})`, true);
    }
    setBusy(false);
  }

  return (
    <div>
      <div className="page-head">
        <h2>Ask your MemoryVerse</h2>
        <p>Find anything in plain English. No folders, no digging — just ask.</p>
      </div>

      <div className="search-box">
        <input
          autoFocus
          placeholder="e.g. show my machine learning projects from 2024"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && run()}
        />
        <button className="btn btn-primary" disabled={busy} onClick={() => run()}>
          {busy ? "…" : "Search"}
        </button>
      </div>

      <div className="suggestions">
        {SUGGESTIONS.map((s) => (
          <span className="suggestion" key={s} onClick={() => run(s)}>
            {s}
          </span>
        ))}
      </div>

      {busy && (
        <div className="empty">
          <div className="spinner" style={{ margin: "0 auto" }} /> Searching your journey…
        </div>
      )}

      {res && !busy && (
        <>
          <div className="answer">
            <div className="label">
              Answer{res.detected_category ? ` · ${res.detected_category}` : ""}
            </div>
            {res.answer}
          </div>

          {res.results.length > 0 && (
            <>
              <div className="section-title">📎 {res.results.length} matching document{res.results.length !== 1 ? "s" : ""}</div>
              <div className="grid" style={{ gap: 12 }}>
                {res.results.map((r) => (
                  <DocumentCard key={r.document.id} doc={r.document} />
                ))}
              </div>
            </>
          )}
        </>
      )}
    </div>
  );
}

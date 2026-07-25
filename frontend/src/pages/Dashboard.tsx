import { useEffect, useState } from "react";
import { api } from "../api";
import type { DocumentItem, Stats } from "../types";
import { CATEGORIES } from "../types";
import { categoryIcon, catColor } from "../lib";
import { DocumentCard } from "../components/DocumentCard";

export function Dashboard({
  refreshKey,
  onNavigate,
  onAsk,
}: {
  refreshKey: number;
  onNavigate: (p: string) => void;
  onAsk: (q: string) => void;
}) {
  const [stats, setStats] = useState<Stats | null>(null);
  const [recent, setRecent] = useState<DocumentItem[]>([]);
  const [q, setQ] = useState("");

  useEffect(() => {
    api.stats().then(setStats).catch(() => {});
    api.listDocuments().then((d) => setRecent(d.slice(0, 4))).catch(() => {});
  }, [refreshKey]);

  const total = stats?.total_documents ?? 0;
  const cats = stats ? CATEGORIES.filter((c) => (stats.by_category[c] ?? 0) > 0) : [];

  if (total === 0) {
    return (
      <div>
        <div className="hero">
          <h1>
            Your <span className="gradient-text">digital identity</span>,<br />
            understood by AI.
          </h1>
          <p className="sub">
            Upload certificates, projects, resumes and internship letters. MemoryVerse reads,
            organizes and connects them into one intelligent, searchable journey.
          </p>
          <button className="btn btn-primary" onClick={() => onNavigate("upload")}>
            📥 Upload your first document
          </button>
        </div>
      </div>
    );
  }

  return (
    <div>
      <div className="hero">
        <h1>
          Your journey, <span className="gradient-text">understood.</span>
        </h1>
        <p className="sub">
          Everything you've built, learned and achieved — read, organized and connected by AI.
          Just ask; never dig through folders again.
        </p>

        <div className="hero-search">
          <input
            placeholder="Ask anything…  e.g. show my AI projects, or my latest resume"
            value={q}
            onChange={(e) => setQ(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && q.trim() && onAsk(q.trim())}
          />
          <button className="btn btn-primary" onClick={() => q.trim() && onAsk(q.trim())}>
            🔍 Ask
          </button>
        </div>

        <div className="hero-stats" style={{ marginTop: 26 }}>
          <div className="hero-stat">
            <div className="n">{total}</div>
            <div className="l">Documents</div>
          </div>
          <div className="hero-stat">
            <div className="n">{stats?.total_skills ?? 0}</div>
            <div className="l">Skills</div>
          </div>
          <div className="hero-stat">
            <div className="n">{cats.length}</div>
            <div className="l">Categories</div>
          </div>
        </div>
      </div>

      <div className="grid stat-grid" style={{ marginBottom: 24 }}>
        {cats.map((c) => (
          <div
            className="card stat-card"
            key={c}
            style={{ cursor: "pointer" }}
            onClick={() => onNavigate("library")}
          >
            <div className="ring" style={{ background: catColor(c) }} />
            <div className="n" style={{ color: catColor(c) }}>
              {stats?.by_category[c]}
            </div>
            <div className="l">
              {categoryIcon[c]} {c}
            </div>
          </div>
        ))}
      </div>

      <div className="grid" style={{ gridTemplateColumns: "1.4fr 1fr", alignItems: "start" }}>
        <div className="card">
          <div className="row between" style={{ marginBottom: 16 }}>
            <div className="section-title" style={{ margin: 0 }}>
              🕒 Recent uploads
            </div>
            <button className="btn btn-ghost" onClick={() => onNavigate("library")}>
              View all
            </button>
          </div>
          <div className="grid" style={{ gap: 12 }}>
            {recent.map((d) => (
              <DocumentCard key={d.id} doc={d} />
            ))}
          </div>
        </div>

        <div className="card">
          <div className="section-title">⚡ Top skills</div>
          <div className="chips">
            {(stats?.top_skills ?? []).map((s) => (
              <span className="chip" key={s.skill} style={{ fontSize: 12 + Math.min(6, s.count) }}>
                {s.skill}
                <span style={{ color: "var(--muted-2)", marginLeft: 6 }}>{s.count}</span>
              </span>
            ))}
          </div>
          <button
            className="btn btn-ghost"
            style={{ marginTop: 20, width: "100%" }}
            onClick={() => onNavigate("graph")}
          >
            🕸 Explore knowledge graph
          </button>
        </div>
      </div>
    </div>
  );
}

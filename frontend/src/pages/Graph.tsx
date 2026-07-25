import { useEffect, useState } from "react";
import { api } from "../api";
import type { GraphResponse } from "../types";
import { KnowledgeGraph } from "../components/KnowledgeGraph";

const LEGEND = [
  { label: "Category", color: "#a855f7" },
  { label: "Document", color: "#6366f1" },
  { label: "Skill", color: "#22d3ee" },
  { label: "Organization", color: "#f59e0b" },
];

export function Graph({ refreshKey }: { refreshKey: number }) {
  const [data, setData] = useState<GraphResponse | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    api
      .graph()
      .then(setData)
      .catch(() => {})
      .finally(() => setLoading(false));
  }, [refreshKey]);

  const empty = !loading && (!data || data.nodes.length === 0);

  return (
    <div>
      <div className="page-head">
        <h2>Knowledge Graph</h2>
        <p>
          How your certifications, skills, projects and internships connect — the relationships that
          define your growth.
        </p>
      </div>

      {loading ? (
        <div className="empty">
          <div className="spinner" style={{ margin: "0 auto" }} /> Building connections…
        </div>
      ) : empty ? (
        <div className="card empty">
          <div className="big">🕸</div>
          <p>Upload a few documents to reveal the connections across your journey.</p>
        </div>
      ) : (
        <div className="grid" style={{ gridTemplateColumns: "1.6fr 1fr", alignItems: "start" }}>
          <div className="graph-wrap">
            <div className="graph-legend">
              {LEGEND.map((l) => (
                <div className="legend-row" key={l.label}>
                  <span className="legend-dot" style={{ background: l.color }} />
                  {l.label}
                </div>
              ))}
            </div>
            <KnowledgeGraph nodes={data!.nodes} edges={data!.edges} />
          </div>

          <div className="grid" style={{ gap: 18 }}>
            <div className="card">
              <div className="section-title">💡 AI Insights</div>
              {data!.insights.map((ins, i) => (
                <div className="insight" key={i}>
                  <span className="spark">◆</span>
                  <span>{ins}</span>
                </div>
              ))}
            </div>
            <div className="card">
              <div className="section-title">🎯 Career paths this points to</div>
              {data!.career_paths.map((c, i) => (
                <div className="insight" key={i}>
                  <span className="spark">→</span>
                  <span>{c}</span>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

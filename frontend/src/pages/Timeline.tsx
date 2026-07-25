import { useEffect, useState } from "react";
import { api } from "../api";
import type { TimelineEvent } from "../types";
import { categoryIcon, catColor } from "../lib";

export function Timeline({ refreshKey }: { refreshKey: number }) {
  const [events, setEvents] = useState<TimelineEvent[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    api
      .timeline()
      .then((r) => setEvents(r.events))
      .catch(() => {})
      .finally(() => setLoading(false));
  }, [refreshKey]);

  // Group consecutive events by year.
  const groups: { year: string; items: TimelineEvent[] }[] = [];
  for (const e of events) {
    const last = groups[groups.length - 1];
    if (last && last.year === e.year) last.items.push(e);
    else groups.push({ year: e.year, items: [e] });
  }

  return (
    <div>
      <div className="page-head">
        <h2>Digital Journey</h2>
        <p>Your growth story, in order — from first certificate to latest achievement.</p>
      </div>

      {loading ? (
        <div className="empty">
          <div className="spinner" style={{ margin: "0 auto" }} />
        </div>
      ) : events.length === 0 ? (
        <div className="card empty">
          <div className="big">📈</div>
          <p>Your timeline will appear here as you add dated documents.</p>
        </div>
      ) : (
        <div className="timeline">
          {groups.map((g) => (
            <div key={g.year}>
              <div className="tl-year">{g.year}</div>
              {g.items.map((e) => {
                const color = catColor(e.category);
                return (
                  <div className="tl-item" key={e.id} style={{ borderColor: `${color}44` }}>
                    <div
                      style={{
                        position: "absolute",
                        left: -9,
                        top: 3,
                        width: 16,
                        height: 16,
                        borderRadius: "50%",
                        background: color,
                        border: "3px solid var(--bg)",
                        boxShadow: `0 0 12px ${color}`,
                      }}
                    />
                    <div className="row" style={{ gap: 8, marginBottom: 4 }}>
                      <span className="badge" style={{ color, borderColor: `${color}66` }}>
                        {categoryIcon[e.category]} {e.category}
                      </span>
                      {e.organization && <span style={{ color: "var(--muted)", fontSize: 13 }}>{e.organization}</span>}
                    </div>
                    <div style={{ fontWeight: 650, fontSize: 15.5 }}>{e.title}</div>
                    {e.summary && (
                      <div style={{ color: "var(--muted)", fontSize: 13.5, margin: "4px 0 8px", lineHeight: 1.5 }}>
                        {e.summary}
                      </div>
                    )}
                    {e.skills.length > 0 && (
                      <div className="chips">
                        {e.skills.slice(0, 6).map((s) => (
                          <span className="chip" key={s}>
                            {s}
                          </span>
                        ))}
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

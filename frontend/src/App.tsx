import { useEffect, useState } from "react";
import { api } from "./api";
import { Dashboard } from "./pages/Dashboard";
import { Upload } from "./pages/Upload";
import { Library } from "./pages/Library";
import { Graph } from "./pages/Graph";
import { Timeline } from "./pages/Timeline";
import { Search } from "./pages/Search";

type Page = "dashboard" | "upload" | "library" | "search" | "graph" | "timeline";

const NAV: { id: Page; label: string; icon: string }[] = [
  { id: "dashboard", label: "Dashboard", icon: "🏠" },
  { id: "search", label: "Smart Search", icon: "🔍" },
  { id: "library", label: "Library", icon: "📚" },
  { id: "graph", label: "Knowledge Graph", icon: "🕸" },
  { id: "timeline", label: "Journey", icon: "📈" },
  { id: "upload", label: "Add Documents", icon: "➕" },
];

export default function App() {
  const [page, setPage] = useState<Page>("dashboard");
  const [refreshKey, setRefreshKey] = useState(0);
  const [llm, setLlm] = useState<{ on: boolean; model: string | null }>({ on: false, model: null });
  const [toast, setToast] = useState<{ msg: string; err: boolean } | null>(null);
  const [searchSeed, setSearchSeed] = useState("");

  useEffect(() => {
    api
      .health()
      .then((h) => setLlm({ on: h.llm_enabled, model: h.model }))
      .catch(() => {});
  }, [refreshKey]);

  function showToast(msg: string, err = false) {
    setToast({ msg, err });
    setTimeout(() => setToast(null), 3200);
  }
  const changed = () => setRefreshKey((k) => k + 1);
  const go = (p: string) => setPage(p as Page);
  const askSearch = (query: string) => {
    setSearchSeed(query);
    setPage("search");
  };

  return (
    <div className="app">
      <aside className="sidebar">
        <div className="brand">
          <div className="logo">M</div>
          <div>
            <h1>MemoryVerse</h1>
            <span>AI Digital Identity</span>
          </div>
        </div>

        {NAV.map((n) => (
          <div
            key={n.id}
            className={`nav-item ${page === n.id ? "active" : ""}`}
            onClick={() => setPage(n.id)}
          >
            <span className="ico">{n.icon}</span>
            {n.label}
          </div>
        ))}

        <div className="sidebar-footer">
          <div className={`llm-pill ${llm.on ? "llm-on" : "llm-off"}`}>
            <span className="dot" />
            {llm.on ? `Groq · ${llm.model}` : "Heuristic mode"}
          </div>
          <div style={{ marginTop: 10, lineHeight: 1.5 }}>
            {llm.on
              ? "AI reasoning active."
              : "Add a GROQ_API_KEY for smarter AI."}
          </div>
        </div>
      </aside>

      <main className="main">
        <div className="page" key={page}>
          {page === "dashboard" && <Dashboard refreshKey={refreshKey} onNavigate={go} onAsk={askSearch} />}
          {page === "search" && <Search toast={showToast} seed={searchSeed} />}
          {page === "library" && <Library refreshKey={refreshKey} toast={showToast} onChanged={changed} />}
          {page === "graph" && <Graph refreshKey={refreshKey} />}
          {page === "timeline" && <Timeline refreshKey={refreshKey} />}
          {page === "upload" && <Upload toast={showToast} onChanged={changed} />}
        </div>
      </main>

      {toast && <div className={`toast ${toast.err ? "err" : ""}`}>{toast.msg}</div>}
    </div>
  );
}

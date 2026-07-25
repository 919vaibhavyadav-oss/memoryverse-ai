import { useEffect, useState } from "react";
import { api } from "../api";
import type { DocumentItem } from "../types";
import { CATEGORIES } from "../types";
import { categoryIcon, catColor } from "../lib";
import { DocumentCard } from "../components/DocumentCard";

export function Library({
  refreshKey,
  toast,
  onChanged,
}: {
  refreshKey: number;
  toast: (msg: string, err?: boolean) => void;
  onChanged: () => void;
}) {
  const [docs, setDocs] = useState<DocumentItem[]>([]);
  const [filter, setFilter] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  function load() {
    setLoading(true);
    api
      .listDocuments()
      .then(setDocs)
      .catch(() => {})
      .finally(() => setLoading(false));
  }

  useEffect(load, [refreshKey]);

  async function del(id: string) {
    try {
      await api.deleteDocument(id);
      setDocs((d) => d.filter((x) => x.id !== id));
      toast("Document deleted");
      onChanged();
    } catch (e: any) {
      toast(`Delete failed (${e.message})`, true);
    }
  }

  const shown = filter ? docs.filter((d) => d.category === filter) : docs;
  const counts = (c: string) => docs.filter((d) => d.category === c).length;

  return (
    <div>
      <div className="page-head">
        <h2>Library</h2>
        <p>Your complete collection — every original file, instantly accessible.</p>
      </div>

      <div className="filter-row">
        <button className={`btn ${filter === null ? "btn-primary" : "btn-ghost"}`} onClick={() => setFilter(null)}>
          All ({docs.length})
        </button>
        {CATEGORIES.filter(counts).map((c) => (
          <button
            key={c}
            className={`btn ${filter === c ? "" : "btn-ghost"}`}
            style={filter === c ? { borderColor: catColor(c), color: catColor(c) } : {}}
            onClick={() => setFilter(c)}
          >
            {categoryIcon[c]} {c} ({counts(c)})
          </button>
        ))}
      </div>

      {loading ? (
        <div className="empty">
          <div className="spinner" style={{ margin: "0 auto" }} />
        </div>
      ) : shown.length === 0 ? (
        <div className="card empty">
          <div className="big">📭</div>
          <p>No documents{filter ? ` in ${filter}` : ""} yet.</p>
        </div>
      ) : (
        <div className="grid" style={{ gap: 12 }}>
          {shown.map((d) => (
            <DocumentCard key={d.id} doc={d} onDelete={del} />
          ))}
        </div>
      )}
    </div>
  );
}

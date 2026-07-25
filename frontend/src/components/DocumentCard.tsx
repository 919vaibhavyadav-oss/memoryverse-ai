import type { DocumentItem } from "../types";
import { api } from "../api";
import { fileIcon, catColor, formatDate, formatSize } from "../lib";

export function DocumentCard({
  doc,
  onDelete,
}: {
  doc: DocumentItem;
  onDelete?: (id: string) => void;
}) {
  const color = catColor(doc.category);
  return (
    <div className="card doc">
      <div className="icon" style={{ boxShadow: `inset 0 0 0 1px ${color}55` }}>
        {fileIcon(doc)}
      </div>
      <div className="body">
        <div className="row between">
          <div className="title">{doc.title}</div>
          <span className="badge" style={{ color, borderColor: `${color}66` }}>
            {doc.category}
          </span>
        </div>
        <div className="meta">
          {doc.organization ? `${doc.organization} · ` : ""}
          {formatDate(doc.event_date)} · {doc.source_url ? "Link" : formatSize(doc.size_bytes)}
        </div>
        {doc.summary && <div className="summary">{doc.summary}</div>}
        {doc.skills.length > 0 && (
          <div className="chips">
            {doc.skills.slice(0, 8).map((s) => (
              <span className="chip" key={s}>
                {s}
              </span>
            ))}
          </div>
        )}
        <div className="row" style={{ marginTop: 12, gap: 8 }}>
          <a className="btn btn-ghost" href={api.fileUrl(doc.id)} target="_blank" rel="noreferrer">
            ⬇ Open original
          </a>
          {doc.source_url && (
            <a className="btn btn-ghost" href={doc.source_url} target="_blank" rel="noreferrer">
              🔗 Visit link
            </a>
          )}
          {onDelete && (
            <button className="btn btn-ghost btn-danger" onClick={() => onDelete(doc.id)}>
              Delete
            </button>
          )}
        </div>
      </div>
    </div>
  );
}

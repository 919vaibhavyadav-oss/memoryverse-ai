import { useRef, useState } from "react";
import { api } from "../api";
import type { DocumentItem } from "../types";
import { DocumentCard } from "../components/DocumentCard";

export function Upload({
  toast,
  onChanged,
}: {
  toast: (msg: string, err?: boolean) => void;
  onChanged: () => void;
}) {
  const [drag, setDrag] = useState(false);
  const [busy, setBusy] = useState(false);
  const [justAdded, setJustAdded] = useState<DocumentItem[]>([]);
  const [url, setUrl] = useState("");
  const [urlTitle, setUrlTitle] = useState("");
  const inputRef = useRef<HTMLInputElement>(null);

  async function handleFiles(files: FileList | null) {
    if (!files || files.length === 0) return;
    setBusy(true);
    const added: DocumentItem[] = [];
    for (const file of Array.from(files)) {
      try {
        const doc = await api.uploadFile(file);
        added.push(doc);
        toast(`✓ ${doc.title} → ${doc.category}`);
      } catch (e: any) {
        toast(`Failed: ${file.name} (${e.message})`, true);
      }
    }
    setJustAdded((prev) => [...added, ...prev]);
    setBusy(false);
    onChanged();
  }

  async function handleUrl() {
    if (!url.trim()) return;
    setBusy(true);
    try {
      const docs = await api.ingestUrl(url.trim(), urlTitle.trim() || undefined);
      setJustAdded((prev) => [...docs, ...prev]);
      toast(
        docs.length === 1
          ? `✓ Added → ${docs[0].category}`
          : `✓ Imported ${docs.length} GitHub repos as Projects`
      );
      setUrl("");
      setUrlTitle("");
      onChanged();
    } catch (e: any) {
      toast(`Failed to add link (${e.message})`, true);
    }
    setBusy(false);
  }

  return (
    <div>
      <div className="page-head">
        <h2>Add to your MemoryVerse</h2>
        <p>Drop any file — the AI reads it, categorizes it, and connects it to your journey.</p>
      </div>

      <div
        className={`dropzone ${drag ? "drag" : ""}`}
        onDragOver={(e) => {
          e.preventDefault();
          setDrag(true);
        }}
        onDragLeave={() => setDrag(false)}
        onDrop={(e) => {
          e.preventDefault();
          setDrag(false);
          handleFiles(e.dataTransfer.files);
        }}
        onClick={() => inputRef.current?.click()}
      >
        <div className="big">{busy ? "⏳" : "📥"}</div>
        <h3 style={{ margin: "4px 0" }}>{busy ? "Processing…" : "Drop files here or click to browse"}</h3>
        <p style={{ color: "var(--muted)", margin: 0 }}>
          PDF · DOCX · TXT · Images · Certificates · Resumes · Reports
        </p>
        <input
          ref={inputRef}
          type="file"
          multiple
          hidden
          onChange={(e) => handleFiles(e.target.files)}
          accept=".pdf,.docx,.txt,.md,.csv,.png,.jpg,.jpeg,.webp"
        />
      </div>

      <div className="card" style={{ marginTop: 20 }}>
        <div className="section-title">🔗 Add a portfolio or GitHub link</div>
        <div style={{ color: "var(--muted)", fontSize: 13, marginTop: -6, marginBottom: 12 }}>
          Paste a <strong>GitHub repo</strong> to import it as a Project (README + languages + topics),
          or your <strong>GitHub profile</strong> to import <em>all</em> your repos at once. Any other portfolio URL works too.
        </div>
        <div className="row" style={{ gap: 10, alignItems: "stretch" }}>
          <input
            placeholder="github.com/your-username  ·  github.com/you/repo  ·  portfolio URL"
            value={url}
            onChange={(e) => setUrl(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && handleUrl()}
          />
          <input
            placeholder="Title (optional)"
            style={{ maxWidth: 220 }}
            value={urlTitle}
            onChange={(e) => setUrlTitle(e.target.value)}
          />
          <button className="btn btn-primary" disabled={busy || !url.trim()} onClick={handleUrl}>
            Add
          </button>
        </div>
      </div>

      {justAdded.length > 0 && (
        <div style={{ marginTop: 26 }}>
          <div className="section-title">✨ Just added &amp; auto-organized</div>
          <div className="grid" style={{ gap: 12 }}>
            {justAdded.map((d) => (
              <DocumentCard key={d.id} doc={d} />
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

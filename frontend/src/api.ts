import type {
  DocumentItem,
  GraphResponse,
  SearchResponse,
  Stats,
  TimelineEvent,
} from "./types";

// In dev, Vite proxies /api to the backend. In production set VITE_API_BASE to
// the deployed backend URL. Accepts a bare host too (scheme is added).
function resolveBase(): string {
  let base: string = (import.meta as any).env?.VITE_API_BASE ?? "";
  base = base.trim().replace(/\/+$/, ""); // strip trailing slash
  if (base && !/^https?:\/\//i.test(base)) base = `https://${base}`;
  return base;
}
const BASE = resolveBase();

async function json<T>(res: Response): Promise<T> {
  if (!res.ok) {
    const detail = await res.json().catch(() => ({}));
    throw new Error(detail.detail || `Request failed (${res.status})`);
  }
  return res.json();
}

export const api = {
  base: BASE,

  fileUrl(docId: string): string {
    return `${BASE}/api/documents/${docId}/file`;
  },

  async health(): Promise<{ status: string; llm_enabled: boolean; model: string | null }> {
    return json(await fetch(`${BASE}/api/health`));
  },

  async stats(): Promise<Stats> {
    return json(await fetch(`${BASE}/api/stats`));
  },

  async listDocuments(category?: string): Promise<DocumentItem[]> {
    const q = category ? `?category=${encodeURIComponent(category)}` : "";
    return json(await fetch(`${BASE}/api/documents${q}`));
  },

  async uploadFile(file: File): Promise<DocumentItem> {
    const form = new FormData();
    form.append("file", file);
    return json(await fetch(`${BASE}/api/ingest/file`, { method: "POST", body: form }));
  },

  async ingestUrl(url: string, title?: string): Promise<DocumentItem[]> {
    const res = await json<{ documents: DocumentItem[] }>(
      await fetch(`${BASE}/api/ingest/url`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ url, title }),
      })
    );
    return res.documents;
  },

  async deleteDocument(id: string): Promise<void> {
    await json(await fetch(`${BASE}/api/documents/${id}`, { method: "DELETE" }));
  },

  async reprocessAll(): Promise<{ reprocessed: number }> {
    return json(await fetch(`${BASE}/api/documents/reprocess`, { method: "POST" }));
  },

  async search(query: string): Promise<SearchResponse> {
    return json(
      await fetch(`${BASE}/api/search`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ query }),
      })
    );
  },

  async graph(): Promise<GraphResponse> {
    return json(await fetch(`${BASE}/api/graph`));
  },

  async timeline(): Promise<{ events: TimelineEvent[] }> {
    return json(await fetch(`${BASE}/api/timeline`));
  },
};

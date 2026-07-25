import { CATEGORY_COLORS } from "./types";

export function fileIcon(doc: { content_type: string; filename: string; source_url: string | null }): string {
  if (doc.source_url) return "🔗";
  const f = doc.filename.toLowerCase();
  if (f.endsWith(".pdf")) return "📕";
  if (f.endsWith(".docx") || f.endsWith(".doc")) return "📘";
  if (/\.(png|jpg|jpeg|webp|gif|bmp|tiff)$/.test(f)) return "🖼️";
  if (/\.(txt|md|csv|json)$/.test(f)) return "📄";
  return "📎";
}

export const categoryIcon: Record<string, string> = {
  Projects: "🛠️",
  Skills: "⚡",
  Certifications: "🎓",
  Internships: "💼",
  Achievements: "🏆",
  Academics: "📚",
};

export function catColor(cat: string | null | undefined): string {
  return (cat && CATEGORY_COLORS[cat]) || "#6366f1";
}

export function formatDate(iso: string | null): string {
  if (!iso) return "Undated";
  const d = new Date(iso);
  if (isNaN(d.getTime())) return iso;
  return d.toLocaleDateString(undefined, { year: "numeric", month: "short", day: "numeric" });
}

export function formatSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

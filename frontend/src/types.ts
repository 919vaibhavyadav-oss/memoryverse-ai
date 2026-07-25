export interface DocumentItem {
  id: string;
  filename: string;
  content_type: string;
  size_bytes: number;
  source_url: string | null;
  category: string;
  title: string;
  organization: string;
  event_date: string | null;
  summary: string;
  skills: string[];
  tags: string[];
  status: string;
  created_at: string | null;
  text_preview: string;
}

export interface Stats {
  total_documents: number;
  by_category: Record<string, number>;
  total_skills: number;
  top_skills: { skill: string; count: number }[];
  llm_enabled: boolean;
}

export interface SearchResultItem {
  document: DocumentItem;
  score: number;
  snippet: string;
}

export interface SearchResponse {
  query: string;
  answer: string;
  detected_category: string | null;
  results: SearchResultItem[];
}

export interface GraphNode {
  id: string;
  label: string;
  type: "document" | "skill" | "organization" | "category";
  category: string | null;
  size: number;
}

export interface GraphEdge {
  source: string;
  target: string;
  relation: string;
}

export interface GraphResponse {
  nodes: GraphNode[];
  edges: GraphEdge[];
  insights: string[];
  career_paths: string[];
}

export interface TimelineEvent {
  id: string;
  date: string | null;
  year: string;
  title: string;
  category: string;
  organization: string;
  summary: string;
  skills: string[];
}

export const CATEGORIES = [
  "Projects",
  "Skills",
  "Certifications",
  "Internships",
  "Achievements",
  "Academics",
] as const;

export const CATEGORY_COLORS: Record<string, string> = {
  Projects: "#6366f1",
  Skills: "#06b6d4",
  Certifications: "#22c55e",
  Internships: "#f59e0b",
  Achievements: "#ec4899",
  Academics: "#a855f7",
};

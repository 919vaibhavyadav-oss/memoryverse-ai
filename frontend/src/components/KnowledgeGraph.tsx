import { useEffect, useMemo, useRef, useState } from "react";
import type { GraphNode, GraphEdge } from "../types";
import { catColor } from "../lib";

const W = 820;
const H = 580;

interface Pos {
  x: number;
  y: number;
}

function nodeColor(n: GraphNode): string {
  if (n.type === "skill") return "#22d3ee";
  if (n.type === "organization") return "#f59e0b";
  return catColor(n.category);
}

function nodeRadius(n: GraphNode): number {
  if (n.type === "category") return 22;
  if (n.type === "document") return 12;
  if (n.type === "organization") return 10;
  return 8 + Math.min(12, n.size * 2.2); // skills grow with connections
}

/** Deterministic Fruchterman–Reingold-style layout. */
function layout(nodes: GraphNode[], edges: GraphEdge[]): Record<string, Pos> {
  const pos: Record<string, Pos> = {};
  const n = nodes.length || 1;
  // Seeded circular start for stable results across renders.
  nodes.forEach((node, i) => {
    const a = (i / n) * Math.PI * 2;
    pos[node.id] = { x: W / 2 + Math.cos(a) * 220, y: H / 2 + Math.sin(a) * 200 };
  });
  if (nodes.length === 0) return pos;

  const k = Math.sqrt((W * H) / n) * 0.62;
  const idx = new Map(nodes.map((nd, i) => [nd.id, i]));
  let temp = W / 8;

  for (let iter = 0; iter < 320; iter++) {
    const disp = nodes.map(() => ({ x: 0, y: 0 }));
    // Repulsion.
    for (let i = 0; i < nodes.length; i++) {
      for (let j = i + 1; j < nodes.length; j++) {
        const a = pos[nodes[i].id];
        const b = pos[nodes[j].id];
        let dx = a.x - b.x;
        let dy = a.y - b.y;
        let dist = Math.hypot(dx, dy) || 0.01;
        const rep = (k * k) / dist;
        dx = (dx / dist) * rep;
        dy = (dy / dist) * rep;
        disp[i].x += dx;
        disp[i].y += dy;
        disp[j].x -= dx;
        disp[j].y -= dy;
      }
    }
    // Attraction along edges.
    for (const e of edges) {
      const i = idx.get(e.source);
      const j = idx.get(e.target);
      if (i === undefined || j === undefined) continue;
      const a = pos[e.source];
      const b = pos[e.target];
      let dx = a.x - b.x;
      let dy = a.y - b.y;
      let dist = Math.hypot(dx, dy) || 0.01;
      const att = (dist * dist) / k;
      dx = (dx / dist) * att;
      dy = (dy / dist) * att;
      disp[i].x -= dx;
      disp[i].y -= dy;
      disp[j].x += dx;
      disp[j].y += dy;
    }
    // Apply with cooling + gentle gravity to center.
    nodes.forEach((node, i) => {
      const p = pos[node.id];
      const d = Math.hypot(disp[i].x, disp[i].y) || 0.01;
      p.x += (disp[i].x / d) * Math.min(d, temp);
      p.y += (disp[i].y / d) * Math.min(d, temp);
      p.x += (W / 2 - p.x) * 0.012;
      p.y += (H / 2 - p.y) * 0.012;
      p.x = Math.max(30, Math.min(W - 30, p.x));
      p.y = Math.max(30, Math.min(H - 30, p.y));
    });
    temp *= 0.985;
  }
  return pos;
}

export function KnowledgeGraph({ nodes, edges }: { nodes: GraphNode[]; edges: GraphEdge[] }) {
  const basePos = useMemo(() => layout(nodes, edges), [nodes, edges]);
  const [pos, setPos] = useState<Record<string, Pos>>(basePos);
  const [hover, setHover] = useState<string | null>(null);
  const dragId = useRef<string | null>(null);
  const svgRef = useRef<SVGSVGElement>(null);

  // Reset positions when the graph data changes.
  useEffect(() => setPos(basePos), [basePos]);

  const neighbors = useMemo(() => {
    const map: Record<string, Set<string>> = {};
    for (const e of edges) {
      (map[e.source] ??= new Set()).add(e.target);
      (map[e.target] ??= new Set()).add(e.source);
    }
    return map;
  }, [edges]);

  function toSvg(clientX: number, clientY: number): Pos {
    const svg = svgRef.current!;
    const rect = svg.getBoundingClientRect();
    return {
      x: ((clientX - rect.left) / rect.width) * W,
      y: ((clientY - rect.top) / rect.height) * H,
    };
  }

  function onMove(e: React.PointerEvent) {
    if (!dragId.current) return;
    const p = toSvg(e.clientX, e.clientY);
    setPos((prev) => ({ ...prev, [dragId.current!]: p }));
  }

  const isDim = (id: string) =>
    hover !== null && id !== hover && !neighbors[hover]?.has(id);

  return (
    <svg
      ref={svgRef}
      viewBox={`0 0 ${W} ${H}`}
      style={{ width: "100%", height: "auto", display: "block" }}
      onPointerMove={onMove}
      onPointerUp={() => (dragId.current = null)}
      onPointerLeave={() => (dragId.current = null)}
    >
      {edges.map((e, i) => {
        const a = pos[e.source];
        const b = pos[e.target];
        if (!a || !b) return null;
        const active = hover !== null && (e.source === hover || e.target === hover);
        const dim = hover !== null && !active;
        return (
          <line
            key={i}
            x1={a.x}
            y1={a.y}
            x2={b.x}
            y2={b.y}
            stroke={active ? "#22d3ee" : "rgba(124,131,255,0.28)"}
            strokeWidth={active ? 1.6 : 1}
            opacity={dim ? 0.18 : active ? 0.9 : 0.5}
          />
        );
      })}
      {nodes.map((n) => {
        const p = pos[n.id];
        if (!p) return null;
        const isHover = n.id === hover;
        const r = nodeRadius(n) * (isHover ? 1.28 : 1);
        const color = nodeColor(n);
        const dim = isDim(n.id);
        const showLabel = n.type === "category" || n.type === "document" || isHover || r >= 12;
        const glow = isHover ? 14 : n.type === "category" ? 9 : 5;
        return (
          <g
            key={n.id}
            transform={`translate(${p.x},${p.y})`}
            style={{ cursor: "grab", opacity: dim ? 0.22 : 1, transition: "opacity 0.2s ease" }}
            onPointerDown={(e) => {
              dragId.current = n.id;
              (e.target as Element).setPointerCapture?.(e.pointerId);
            }}
            onMouseEnter={() => setHover(n.id)}
            onMouseLeave={() => setHover(null)}
          >
            <circle
              r={r}
              fill={color}
              fillOpacity={n.type === "category" ? 0.32 : 0.92}
              stroke={color}
              strokeWidth={n.type === "category" ? 2 : 1.5}
              style={{
                filter: `drop-shadow(0 0 ${glow}px ${color})`,
                transition: "r 0.18s ease, filter 0.18s ease",
              }}
            />
            {showLabel && (
              <text
                className="node-label"
                y={r + 13}
                textAnchor="middle"
                style={{ fontWeight: isHover ? 800 : 600 }}
              >
                {n.label.length > 24 ? n.label.slice(0, 22) + "…" : n.label}
              </text>
            )}
          </g>
        );
      })}
    </svg>
  );
}

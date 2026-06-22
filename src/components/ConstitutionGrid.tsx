import { useEffect, useMemo, useRef } from "react";
import type { Agg, Clause } from "../app/types";
import { buildBlocks, computeLayout, hitTest, PITCH, SQUARE, type Layout } from "../app/layout";
import { CONFLICT_BORDER, NEUTRAL_FILL, styleForVerse } from "../app/color";

interface Props {
  clauses: Clause[];
  groups: string[];
  width: number;
  scoreMap: Map<string, Agg | null>; // clauseId -> active aggregate (or null = neutral)
  selectedId: string | null;
  hoverId: string | null;
  onHover: (id: string | null, x: number, y: number) => void;
  onPick: (id: string | null) => void;
}

export default function ConstitutionGrid({
  clauses, groups, width, scoreMap, selectedId, hoverId, onHover, onPick,
}: Props) {
  const baseRef = useRef<HTMLCanvasElement>(null);
  const overlayRef = useRef<HTMLCanvasElement>(null);

  const layout: Layout = useMemo(
    () => computeLayout(buildBlocks(clauses), groups, width),
    [clauses, groups, width],
  );

  const pos = useMemo(() => {
    const m = new Map<string, [number, number]>();
    for (const b of layout.blocks) {
      b.clauseIds.forEach((id, i) => {
        const col = i % b.cols, row = Math.floor(i / b.cols);
        m.set(id, [b.gx + col * PITCH, b.gy + row * PITCH]);
      });
    }
    return m;
  }, [layout]);

  useEffect(() => {
    const cv = baseRef.current; if (!cv) return;
    const dpr = window.devicePixelRatio || 1;
    cv.width = layout.width * dpr; cv.height = layout.height * dpr;
    cv.style.width = `${layout.width}px`; cv.style.height = `${layout.height}px`;
    const ctx = cv.getContext("2d")!;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, layout.width, layout.height);

    for (const h of layout.headers) {
      ctx.fillStyle = "#cbd5e1";
      ctx.font = "600 16px system-ui, sans-serif";
      ctx.fillText(h.name.toUpperCase(), h.x, h.y + 18);
      ctx.strokeStyle = "#334155"; ctx.lineWidth = 1;
      ctx.beginPath(); ctx.moveTo(h.x, h.y + 24); ctx.lineTo(layout.width - 14, h.y + 24); ctx.stroke();
    }

    ctx.font = "11px system-ui, sans-serif";
    for (const b of layout.blocks) {
      ctx.fillStyle = "#94a3b8";
      ctx.fillText(b.label, b.lx, b.ly);
      b.clauseIds.forEach((id, i) => {
        const col = i % b.cols, row = Math.floor(i / b.cols);
        const x = b.gx + col * PITCH, y = b.gy + row * PITCH;
        const agg = scoreMap.get(id);
        if (!agg) {
          ctx.globalAlpha = 1; ctx.fillStyle = "#1e293b";
          ctx.fillRect(x, y, SQUARE, SQUARE); return;
        }
        const st = styleForVerse(agg.signed, agg.conf, agg.conflict, agg.duality);
        ctx.globalAlpha = st.confidence;
        ctx.fillStyle = st.fill === NEUTRAL_FILL ? "#cbd5e1" : st.fill;
        ctx.fillRect(x, y, SQUARE, SQUARE);
        ctx.globalAlpha = 1;
        if (st.duality) {
          ctx.strokeStyle = "rgba(255,255,255,0.7)"; ctx.lineWidth = 1;
          ctx.beginPath(); ctx.moveTo(x, y + SQUARE); ctx.lineTo(x + SQUARE, y); ctx.stroke();
        }
        if (st.conflict) {
          ctx.strokeStyle = CONFLICT_BORDER; ctx.lineWidth = 2;
          ctx.strokeRect(x + 1, y + 1, SQUARE - 2, SQUARE - 2);
        }
      });
    }
    ctx.globalAlpha = 1;
  }, [layout, scoreMap]);

  useEffect(() => {
    const cv = overlayRef.current; if (!cv) return;
    const dpr = window.devicePixelRatio || 1;
    cv.width = layout.width * dpr; cv.height = layout.height * dpr;
    cv.style.width = `${layout.width}px`; cv.style.height = `${layout.height}px`;
    const ctx = cv.getContext("2d")!;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, layout.width, layout.height);
    const ring = (id: string | null, color: string, lw: number, grow: number) => {
      if (!id) return;
      const p = pos.get(id); if (!p) return;
      ctx.strokeStyle = color; ctx.lineWidth = lw;
      ctx.strokeRect(p[0] - grow, p[1] - grow, SQUARE + 2 * grow, SQUARE + 2 * grow);
    };
    ring(selectedId, "#ffffff", 2, 1.5);
    ring(hoverId, "#38bdf8", 2, 1.5);
  }, [layout, pos, selectedId, hoverId]);

  const idAt = (e: React.MouseEvent): string | null => {
    const rect = overlayRef.current!.getBoundingClientRect();
    return hitTest(layout, e.clientX - rect.left, e.clientY - rect.top)?.clauseId ?? null;
  };

  return (
    <div className="grid-wrap" style={{ position: "relative", width: layout.width, height: layout.height }}>
      <canvas ref={baseRef} style={{ position: "absolute", left: 0, top: 0 }} />
      <canvas
        ref={overlayRef}
        style={{ position: "absolute", left: 0, top: 0, cursor: "pointer" }}
        onMouseMove={(e) => onHover(idAt(e), e.clientX, e.clientY)}
        onMouseLeave={() => onHover(null, 0, 0)}
        onClick={(e) => onPick(idAt(e))}
      />
    </div>
  );
}

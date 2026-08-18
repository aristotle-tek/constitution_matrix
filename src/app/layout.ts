import type { Clause } from "./types";

export const SQUARE = 16;
export const GAP = 3;
export const PITCH = SQUARE + GAP;
export const COLS = 12;
export const LABEL_H = 18;
export const BLOCK_GAP_X = 18;
export const BLOCK_GAP_Y = 16;
export const SECTION_HEADER_H = 30;
export const SECTION_GAP = 10;
export const PAD = 14;

export interface Block {
  label: string;
  group: string;
  clauseIds: string[];
  cols: number;
  rows: number;
  gx: number;
  gy: number;
  lx: number;
  ly: number;
  blockW: number;
}

export interface SectionHeader { name: string; x: number; y: number; }
export interface Layout { blocks: Block[]; headers: SectionHeader[]; width: number; height: number; }

// Ordered blocks (Preamble, Article I.., Amendment 1..) preserving clause order.
export function buildBlocks(clauses: Clause[]): { label: string; group: string; clauseIds: string[] }[] {
  const out: { label: string; group: string; clauseIds: string[] }[] = [];
  let cur: { label: string; group: string; clauseIds: string[] } | null = null;
  for (const c of clauses) {
    if (!cur || cur.label !== c.label) {
      cur = { label: c.label, group: c.group, clauseIds: [] };
      out.push(cur);
    }
    cur.clauseIds.push(c.id);
  }
  return out;
}

// Measure a block label at the font the grid draws it with, so narrow blocks (few
// clauses) are widened enough that their label never overflows into the next block.
export const LABEL_FONT = "11px system-ui, sans-serif";
let _measureCtx: CanvasRenderingContext2D | null = null;
function labelWidth(text: string): number {
  if (typeof document === "undefined") return text.length * 7;
  if (!_measureCtx) _measureCtx = document.createElement("canvas").getContext("2d");
  if (!_measureCtx) return text.length * 7;
  _measureCtx.font = LABEL_FONT;
  return _measureCtx.measureText(text).width;
}

export function computeLayout(
  blocks: { label: string; group: string; clauseIds: string[] }[],
  groupOrder: string[],
  containerWidth: number,
): Layout {
  const outBlocks: Block[] = [];
  const headers: SectionHeader[] = [];
  let y = PAD;

  for (const group of groupOrder) {
    const groupBlocks = blocks.filter((b) => b.group === group);
    if (groupBlocks.length === 0) continue;
    headers.push({ name: group, x: PAD, y });
    y += SECTION_HEADER_H;

    let x = PAD;
    let shelfMaxH = 0;
    for (const b of groupBlocks) {
      const cols = Math.min(COLS, Math.max(1, b.clauseIds.length));
      const rows = Math.ceil(b.clauseIds.length / cols);
      // widen the block so the label always fits (fixes narrow-block label overlap)
      const blockW = Math.max(cols * PITCH, Math.ceil(labelWidth(b.label)) + 8);
      const blockH = LABEL_H + rows * PITCH;
      if (x + blockW > containerWidth - PAD && x > PAD) {
        x = PAD;
        y += shelfMaxH + BLOCK_GAP_Y;
        shelfMaxH = 0;
      }
      outBlocks.push({
        label: b.label, group: b.group, clauseIds: b.clauseIds,
        cols, rows, lx: x, ly: y + 13, gx: x, gy: y + LABEL_H, blockW,
      });
      shelfMaxH = Math.max(shelfMaxH, blockH);
      x += blockW + BLOCK_GAP_X;
    }
    y += shelfMaxH + SECTION_GAP + BLOCK_GAP_Y;
  }
  return { blocks: outBlocks, headers, width: containerWidth, height: y + PAD };
}

export interface Hit { block: Block; localIndex: number; clauseId: string; }

export function hitTest(layout: Layout, mx: number, my: number): Hit | null {
  for (const b of layout.blocks) {
    if (mx < b.gx || my < b.gy) continue;
    const col = Math.floor((mx - b.gx) / PITCH);
    const row = Math.floor((my - b.gy) / PITCH);
    if (col < 0 || col >= b.cols || row < 0 || row >= b.rows) continue;
    const li = row * b.cols + col;
    if (li >= b.clauseIds.length) continue;
    return { block: b, localIndex: li, clauseId: b.clauseIds[li] };
  }
  return null;
}

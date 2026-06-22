import type { Agg, AxisKey, Clause, Interp } from "./types";

const CRED = 0.6;
const POS: Record<AxisKey, keyof Interp> = { pl: "liberty", fs: "federal" };
const NEG: Record<AxisKey, keyof Interp> = { pl: "power", fs: "state" };

export function aggregate(interps: Interp[], axis: AxisKey): Agg | null {
  if (interps.length === 0) return null;
  const pk = POS[axis], nk = NEG[axis];
  const w = interps.reduce((s, i) => s + i.confidence, 0) || 1e-9;
  const pos = interps.reduce((s, i) => s + (i[pk] as number) * i.confidence, 0) / w;
  const neg = interps.reduce((s, i) => s + (i[nk] as number) * i.confidence, 0) / w;
  const conf = interps.reduce((s, i) => s + i.confidence, 0) / interps.length;

  const byLens = new Map<string, Interp[]>();
  for (const it of interps) {
    const a = byLens.get(it.lens) ?? [];
    a.push(it); byLens.set(it.lens, a);
  }
  const signedByLens: number[] = [];
  byLens.forEach((grp) => {
    const gw = grp.reduce((s, i) => s + i.confidence, 0) || 1e-9;
    const gp = grp.reduce((s, i) => s + (i[pk] as number) * i.confidence, 0) / gw;
    const gn = grp.reduce((s, i) => s + (i[nk] as number) * i.confidence, 0) / gw;
    if (Math.max(...grp.map((i) => i.confidence)) >= CRED) signedByLens.push(gp - gn);
  });
  const conflict = signedByLens.length > 1 ? Math.max(...signedByLens) - Math.min(...signedByLens) : 0;
  const duality = interps.some((i) => (i[pk] as number) >= 0.6 && (i[nk] as number) >= 0.6) ? 1 : 0;
  return { signed: pos - neg, conf, conflict, duality };
}

// Active per-clause score for the chosen axis, optionally filtered by lens / theme.
export function clauseAgg(
  c: Clause, axis: AxisKey, lens: string, theme: string | null,
): Agg | null {
  if (lens === "all" && !theme) return c.agg[axis]; // precomputed default
  const interps = c.interpretations.filter(
    (i) => (lens === "all" || i.lens === lens) && (!theme || i.themes.includes(theme)),
  );
  return aggregate(interps, axis);
}

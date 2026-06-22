// Colorblind-safe diverging scale: teal (liberation, +) <-> amber/brown (order, -).
// Never color-only: glyphs + opacity carry redundant signal.

const NEUTRAL = "#e5e7eb";
export const CONFLICT_BORDER = "#7c3aed"; // purple

// Spread of credible per-lens signed scores above which a clause is "strongly contested".
// Tuned from the Constitution data (conflict maxes ~0.6 on power/liberty, ~1.15 on fed/state):
// 0.4 flags ~7-12% of clauses.
export const CONFLICT_THRESHOLD = 0.4;

// stops from -1 .. +1
const STOPS: [number, [number, number, number]][] = [
  [-1.0, [120, 53, 15]],   // deep brown  #78350f
  [-0.5, [217, 119, 6]],   // amber       #d97706
  [-0.15, [253, 230, 138]], // pale amber #fde68a
  [0.0, [229, 231, 235]],  // gray
  [0.15, [153, 246, 228]], // pale teal   #99f6e4
  [0.5, [13, 148, 136]],   // teal        #0d9488
  [1.0, [15, 76, 64]],     // deep teal   #0f4c40
];

function lerp(a: number, b: number, t: number) {
  return Math.round(a + (b - a) * t);
}

export function colorForSigned(signed: number): string {
  const s = Math.max(-1, Math.min(1, signed));
  for (let i = 0; i < STOPS.length - 1; i++) {
    const [s0, c0] = STOPS[i];
    const [s1, c1] = STOPS[i + 1];
    if (s >= s0 && s <= s1) {
      const t = s1 === s0 ? 0 : (s - s0) / (s1 - s0);
      return `rgb(${lerp(c0[0], c1[0], t)},${lerp(c0[1], c1[1], t)},${lerp(c0[2], c1[2], t)})`;
    }
  }
  return NEUTRAL;
}

export const NEUTRAL_FILL = NEUTRAL;

export function glyphForState(signed: number, conflict: number, annotated: boolean): string {
  if (!annotated) return "·";
  if (conflict >= CONFLICT_THRESHOLD) return "±";
  if (signed > 0.15) return "+";
  if (signed < -0.15) return "−";
  return "·";
}

export interface CellStyle {
  fill: string;
  conflict: boolean;
  duality: boolean;
  confidence: number; // opacity
}

export function styleForVerse(
  signed: number,
  confidence: number,
  conflict: number,
  duality: number,
): CellStyle {
  const isConflict = conflict >= CONFLICT_THRESHOLD;
  return {
    fill: isConflict ? NEUTRAL : colorForSigned(signed),
    conflict: isConflict,
    duality: duality > 0 && !isConflict,
    confidence: Math.max(0.35, Math.min(1, confidence)),
  };
}

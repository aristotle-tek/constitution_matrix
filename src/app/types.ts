export type AxisKey = "pl" | "fs"; // power/liberty | federal/state

export interface Interp {
  lens: string;
  power: number;
  liberty: number;
  federal: number;
  state: number;
  confidence: number;
  themes: string[];
  rationale: string;
}

export interface Agg {
  signed: number;
  conf: number;
  conflict: number;
  duality: number;
}

export interface Clause {
  id: string;
  index: number;
  group: string; // Preamble | Articles | Amendments
  label: string; // "Article I", "Amendment 14", "Preamble"
  ref: string; // "Art. I, §8, cl. 4"
  text: string;
  summary: string;
  clause_type: string;
  interpretations: Interp[];
  agg: { pl: Agg | null; fs: Agg | null };
}

export interface Meta {
  axes: Record<string, { pos: string; neg: string; label: string }>;
  groups: string[];
  lenses: string[];
  lens_display: Record<string, string>;
  themes: { code: string; display: string }[];
  clause_types: { code: string; display: string }[];
}

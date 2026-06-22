import type { AxisKey } from "./types";

export interface AppState {
  axis: AxisKey; // pl | fs
  lens: string; // "all" or a lens code
  theme: string | null;
  clauseType: string | null;
  contestedOnly: boolean;
  selected: string | null; // clause id
}

export const DEFAULT_STATE: AppState = {
  axis: "pl",
  lens: "all",
  theme: null,
  clauseType: null,
  contestedOnly: false,
  selected: null,
};

export function readUrl(): AppState {
  const p = new URLSearchParams(window.location.search);
  const axis = p.get("axis") === "fs" ? "fs" : "pl";
  return {
    axis,
    lens: p.get("lens") || "all",
    theme: p.get("theme"),
    clauseType: p.get("type"),
    contestedOnly: p.get("contested") === "1",
    selected: p.get("clause"),
  };
}

export function writeUrl(s: AppState) {
  const p = new URLSearchParams();
  if (s.axis !== "pl") p.set("axis", s.axis);
  if (s.lens !== "all") p.set("lens", s.lens);
  if (s.theme) p.set("theme", s.theme);
  if (s.clauseType) p.set("type", s.clauseType);
  if (s.contestedOnly) p.set("contested", "1");
  if (s.selected) p.set("clause", s.selected);
  const qs = p.toString();
  window.history.replaceState(null, "", qs ? `?${qs}` : window.location.pathname);
}

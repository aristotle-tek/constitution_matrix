import type { Clause, Meta } from "./types";

async function getJson<T>(path: string): Promise<T> {
  const r = await fetch(path);
  if (!r.ok) throw new Error(`failed to load ${path}: ${r.status}`);
  return r.json() as Promise<T>;
}

export interface AppData {
  clauses: Clause[];
  meta: Meta;
  byId: Map<string, Clause>;
}

export async function loadAppData(): Promise<AppData> {
  const [clauses, meta] = await Promise.all([
    getJson<Clause[]>("/data/clauses.json"),
    getJson<Meta>("/data/meta.json"),
  ]);
  return { clauses, meta, byId: new Map(clauses.map((c) => [c.id, c])) };
}

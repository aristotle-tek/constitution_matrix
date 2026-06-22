import { useCallback, useEffect, useMemo, useState } from "react";
import { loadAppData, type AppData } from "./app/data";
import { clauseAgg } from "./app/aggregate";
import { CONFLICT_THRESHOLD } from "./app/color";
import { DEFAULT_STATE, readUrl, writeUrl, type AppState } from "./app/urlState";
import type { Agg } from "./app/types";
import ConstitutionGrid from "./components/ConstitutionGrid";
import Toolbar from "./components/Toolbar";
import Legend from "./components/Legend";
import DetailPanel from "./components/DetailPanel";

export default function App() {
  const [data, setData] = useState<AppData | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [state, setStateRaw] = useState<AppState>({ ...DEFAULT_STATE, ...readUrl() });
  const [hover, setHover] = useState<{ id: string; x: number; y: number } | null>(null);
  const [width, setWidth] = useState<number>(typeof window !== "undefined" ? window.innerWidth - 40 : 1200);

  useEffect(() => { loadAppData().then(setData).catch((e) => setError(String(e))); }, []);
  useEffect(() => {
    const onResize = () => setWidth(window.innerWidth - 40);
    window.addEventListener("resize", onResize); onResize();
    return () => window.removeEventListener("resize", onResize);
  }, []);

  const setState = useCallback((patch: Partial<AppState>) => {
    setStateRaw((s) => { const next = { ...s, ...patch }; writeUrl(next); return next; });
  }, []);

  const scoreMap = useMemo(() => {
    const m = new Map<string, Agg | null>();
    if (!data) return m;
    for (const c of data.clauses) {
      if (state.clauseType && c.clause_type !== state.clauseType) { m.set(c.id, null); continue; }
      let agg = clauseAgg(c, state.axis, state.lens, state.theme);
      if (state.contestedOnly && (!agg || agg.conflict < CONFLICT_THRESHOLD)) agg = null;
      m.set(c.id, agg ?? null);
    }
    return m;
  }, [data, state.axis, state.lens, state.theme, state.clauseType, state.contestedOnly]);

  if (error) return <div className="fatal">Failed to load data: {error}</div>;
  if (!data) return <div className="loading">Loading the Constitution…</div>;

  const selected = state.selected ? data.byId.get(state.selected) ?? null : null;
  const hoverClause = hover ? data.byId.get(hover.id) : null;
  const hoverAgg = hover ? scoreMap.get(hover.id) : null;

  return (
    <div className="app">
      <Toolbar meta={data.meta} state={state} setState={setState} />
      <Legend axis={state.axis} meta={data.meta} />
      <div className="main">
        <div className="grid-scroll">
          <ConstitutionGrid
            clauses={data.clauses}
            groups={data.meta.groups}
            width={width - (selected ? 380 : 0)}
            scoreMap={scoreMap}
            selectedId={state.selected}
            hoverId={hover?.id ?? null}
            onHover={(id, x, y) => setHover(id ? { id, x, y } : null)}
            onPick={(id) => setState({ selected: id })}
          />
        </div>
        {selected && (
          <DetailPanel clause={selected} axis={state.axis} lens={state.lens} meta={data.meta}
            onClose={() => setState({ selected: null })} />
        )}
      </div>

      {hover && hoverClause && (
        <div className="tooltip" style={{ left: hover.x + 14, top: hover.y + 14 }}>
          <div className="tt-ref">{hoverClause.ref}</div>
          {hoverAgg ? (
            <>
              <div>signed {hoverAgg.signed.toFixed(2)} · conf {hoverAgg.conf.toFixed(2)}
                {hoverAgg.conflict >= CONFLICT_THRESHOLD && <span className="tt-contested"> · ± contested</span>}</div>
              {hoverClause.summary && <div className="tt-themes">{hoverClause.summary}</div>}
              <div className="tt-hint">click for the interpretive methods</div>
            </>
          ) : <div className="dim">{hoverClause.summary || "unscored for this view"}</div>}
        </div>
      )}
    </div>
  );
}

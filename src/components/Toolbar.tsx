import type { Meta, AxisKey } from "../app/types";
import type { AppState } from "../app/urlState";

interface Props {
  meta: Meta;
  state: AppState;
  setState: (patch: Partial<AppState>) => void;
}

export default function Toolbar({ meta, state, setState }: Props) {
  return (
    <div className="toolbar">
      <div className="brand">
        <span className="brand-title">Constitution Matrix</span>
        <span className="brand-sub">
          how clauses are <em>commonly read</em> — power ⇄ liberty · federal ⇄ state ·{" "}
          <a className="about-link" href="#about">About</a>
        </span>
      </div>

      <div className="control">
        <label>Axis (color)</label>
        <div className="seg">
          {(["pl", "fs"] as AxisKey[]).map((a) => (
            <button key={a} className={state.axis === a ? "seg-btn active" : "seg-btn"}
              onClick={() => setState({ axis: a })}>
              {a === "pl" ? "Power ⇄ Liberty" : "Federal ⇄ State"}
            </button>
          ))}
        </div>
      </div>

      <div className="control">
        <label>Interpretive method</label>
        <select value={state.lens} onChange={(e) => setState({ lens: e.target.value })}>
          <option value="all">All methods (blended)</option>
          {meta.lenses.map((l) => (
            <option key={l} value={l}>{meta.lens_display[l] ?? l}</option>
          ))}
        </select>
      </div>

      <div className="control">
        <label>Theme</label>
        <select value={state.theme ?? ""} onChange={(e) => setState({ theme: e.target.value || null })}>
          <option value="">None</option>
          {meta.themes.map((t) => (
            <option key={t.code} value={t.code}>{t.display}</option>
          ))}
        </select>
      </div>

      <div className="control">
        <label>Clause type</label>
        <select value={state.clauseType ?? ""} onChange={(e) => setState({ clauseType: e.target.value || null })}>
          <option value="">All types</option>
          {meta.clause_types.map((c) => (
            <option key={c.code} value={c.code}>{c.display}</option>
          ))}
        </select>
      </div>

      <div className="control checks">
        <label className="chk">
          <input type="checkbox" checked={state.contestedOnly}
            onChange={(e) => setState({ contestedOnly: e.target.checked })} />
          Contested only
        </label>
      </div>
    </div>
  );
}

import type { AxisKey, Clause, Interp, Meta } from "../app/types";
import { aggregate } from "../app/aggregate";
import { colorForSigned, glyphForState, CONFLICT_THRESHOLD } from "../app/color";

const ROMAN = ["", "i", "ii", "iii", "iv", "v", "vi", "vii", "viii", "ix", "x", "xi", "xii",
  "xiii", "xiv", "xv", "xvi", "xvii", "xviii", "xix", "xx", "xxi", "xxii", "xxiii", "xxiv",
  "xxv", "xxvi", "xxvii"];

function liiUrl(c: Clause): string {
  const base = "https://www.law.cornell.edu/constitution";
  if (c.id === "PREAMBLE") return `${base}/preamble`;
  let m = c.id.match(/^A(\d+)\.S(\d+)/);
  if (m) return `${base}/article${ROMAN[+m[1]]}#section${m[2]}`;
  m = c.id.match(/^A(\d+)/);
  if (m) return `${base}/article${ROMAN[+m[1]]}`;
  m = c.id.match(/^AM(\d+)/);
  if (m) return `${base}/amendment${ROMAN[+m[1]]}`;
  return base;
}

function Bar({ value, color, label }: { value: number; color: string; label: string }) {
  return (
    <div className="bar-row">
      <span className="bar-label">{label}</span>
      <div className="bar-track"><div className="bar-fill" style={{ width: `${Math.round(value * 100)}%`, background: color }} /></div>
      <span className="bar-val">{value.toFixed(2)}</span>
    </div>
  );
}

function Card({ it, meta, themeMap }: { it: Interp; meta: Meta; themeMap: Map<string, string> }) {
  return (
    <div className="interp-card">
      <div className="interp-head">{meta.lens_display[it.lens] ?? it.lens}</div>
      <Bar value={it.power} color="#d97706" label="power" />
      <Bar value={it.liberty} color="#0d9488" label="liberty" />
      <Bar value={it.federal} color="#6366f1" label="federal" />
      <Bar value={it.state} color="#b45309" label="state" />
      <div className="interp-meta">confidence {it.confidence.toFixed(2)}</div>
      {it.themes.length > 0 && (
        <div className="theme-chips">
          {it.themes.map((t) => <span className="chip" key={t}>{themeMap.get(t) ?? t}</span>)}
        </div>
      )}
      {it.rationale && <div className="interp-rationale">{it.rationale}</div>}
    </div>
  );
}

interface Props {
  clause: Clause | null;
  axis: AxisKey;
  lens: string;
  meta: Meta;
  onClose: () => void;
}

export default function DetailPanel({ clause, axis, lens, meta, onClose }: Props) {
  if (!clause) return null;
  const themeMap = new Map(meta.themes.map((t) => [t.code, t.display]));
  const a = meta.axes[axis === "pl" ? "power_liberty" : "federal_state"];
  const shown = lens === "all" ? clause.interpretations
    : clause.interpretations.filter((i) => i.lens === lens);
  const interps = shown.length ? shown : clause.interpretations;
  const agg = aggregate(interps, axis);
  const contested = (clause.agg[axis]?.conflict ?? 0) >= CONFLICT_THRESHOLD;

  return (
    <aside className="detail">
      <div className="detail-head">
        <div>
          <div className="detail-ref">{clause.ref}</div>
          <div className="about-lens">
            These are <strong>modern interpretive frames</strong> applied to the text — how the clause is
            commonly read, not its single "true" meaning.
          </div>
        </div>
        <button className="x" onClick={onClose}>×</button>
      </div>

      <blockquote className="verse-text">{clause.text}</blockquote>

      <div className="passage-head">
        <span className="passage-label">{clause.label}</span>
        <span className="badge">{meta.clause_types.find((c) => c.code === clause.clause_type)?.display ?? clause.clause_type}</span>
      </div>
      {clause.summary && <div className="passage-summary">{clause.summary}</div>}

      {agg && (
        <div className="agg-line">
          <span className="glyph-big">{glyphForState(agg.signed, clause.agg[axis]?.conflict ?? 0, true)}</span>
          <span className="sw-inline" style={{ background: colorForSigned(agg.signed) }} />
          <span>{a.label}: {agg.signed >= 0 ? a.pos : a.neg} {Math.abs(agg.signed).toFixed(2)}</span>
          <span className="dim">· conf {agg.conf.toFixed(2)}</span>
          {contested && <span className="contested-tag">contested</span>}
        </div>
      )}
      {contested && <div className="contested-note">Methods give opposite readings — shown below.</div>}

      <div className="interp-grid">
        {interps.map((it, i) => <Card key={`${it.lens}-${i}`} it={it} meta={meta} themeMap={themeMap} />)}
      </div>

      <div className="links">
        <a target="_blank" rel="noreferrer" href={liiUrl(clause)}>Cornell LII ↗</a>
        <a target="_blank" rel="noreferrer"
          href={`https://constitution.congress.gov/search/?q=${encodeURIComponent(clause.ref)}`}>Constitution Annotated ↗</a>
      </div>
    </aside>
  );
}

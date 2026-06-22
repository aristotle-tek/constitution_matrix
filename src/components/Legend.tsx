import { colorForSigned } from "../app/color";
import type { AxisKey, Meta } from "../app/types";

export default function Legend({ axis, meta }: { axis: AxisKey; meta: Meta }) {
  const a = meta.axes[axis === "pl" ? "power_liberty" : "federal_state"];
  const pos = a.pos[0].toUpperCase() + a.pos.slice(1);
  const neg = a.neg[0].toUpperCase() + a.neg.slice(1);
  const items: [number, string, string][] = [
    [1.0, "+", `Strong ${pos.toLowerCase()}`],
    [0.5, "+", `Mild ${pos.toLowerCase()}`],
    [0.0, "·", "Neutral"],
    [-0.5, "−", `Mild ${neg.toLowerCase()}`],
    [-1.0, "−", `Strong ${neg.toLowerCase()}`],
  ];
  return (
    <div className="legend">
      <div className="legend-row">
        {items.map(([s, g, label]) => (
          <div className="legend-item" key={s}>
            <span className="sw" style={{ background: colorForSigned(s) }} />
            <span className="glyph">{g}</span><span>{label}</span>
          </div>
        ))}
      </div>
      <div className="legend-row">
        <div className="legend-item"><span className="sw conflict" /> <span className="glyph">±</span>
          <span>Methods disagree (contested)</span></div>
        <div className="legend-item"><span className="sw duality" />
          <span>Dual: one reading, both poles</span></div>
        <div className="legend-item"><span className="sw" style={{ background: "#1e293b" }} />
          <span>Unscored</span></div>
        <div className="legend-item dim">Opacity = confidence</div>
      </div>
    </div>
  );
}

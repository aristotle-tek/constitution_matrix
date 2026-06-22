import { colorForSigned } from "../app/color";

const METHODS: [string, string][] = [
  ["Originalism", "The original public meaning of the words at ratification."],
  ["Textualism", "The plain text, structure, and ordinary meaning."],
  ["Living constitutionalism", "Meaning evolves with society's changing values."],
  ["Common-law / precedent", "Incremental, case-by-case development through doctrine."],
  ["Structuralism", "Inferences from the document's overall design and relationships."],
  ["Pragmatism", "The reading that produces the most workable consequences."],
  ["Common-good", "Natural-law / common-good ends over individual autonomy."],
  ["Popular constitutionalism", "The people and movements, not only courts, shape meaning."],
  ["Critical (CLS / CRT / feminist)", "How clauses encode and entrench power, race, and gender."],
];

function Sw({ s, label, glyph }: { s: number; label: string; glyph: string }) {
  return <div className="about-sw"><span className="sw" style={{ background: colorForSigned(s) }} /><span className="glyph">{glyph}</span> {label}</div>;
}

export default function About() {
  return (
    <div className="about-page">
      <div className="about-inner">
        <a className="back-link" href="#">← Back to the matrix</a>
        <h1>Constitution Matrix</h1>
        <p className="lede">
          The U.S. Constitution as a grid of <strong>147 clauses</strong> in document order. Color encodes
          how each clause is <strong>commonly read</strong> along two independent axes you can switch between —
          <em> government power ⇄ individual liberty</em> and <em>federal ⇄ state</em> — across nine
          interpretive methods. It is <strong>descriptive, not declarative</strong>: it maps where
          interpretive pressure sits and where methods disagree, never "the one correct reading."
        </p>

        <h2>Two axes, switchable</h2>
        <p>
          Each reading scores four independent 0–1 magnitudes: <strong>power</strong> (expands/centralizes
          government), <strong>liberty</strong> (protects the individual / limits government),
          <strong> federal</strong> (empowers the national government), and <strong>state</strong> (reserves
          authority to the states). The <em>Axis</em> toggle colors the grid by either pair; the signed score
          is the positive pole minus the negative. Confidence is opacity.
        </p>

        <h2>Reading the colors</h2>
        <div className="about-legend">
          <Sw s={1} glyph="+" label="Strong positive pole (liberty / federal)" />
          <Sw s={0} glyph="·" label="Neutral" />
          <Sw s={-1} glyph="−" label="Strong negative pole (power / state)" />
        </div>
        <p>
          A <span className="hl-conflict">purple border</span> (<code>±</code>) marks clauses where the
          methods give opposite signed readings — the genuinely contested ones (the Commerce Clause, the
          Second Amendment, the Necessary &amp; Proper Clause). A diagonal texture marks a single reading
          that is high on both poles at once.
        </p>

        <h2>The interpretive methods</h2>
        <p>The <strong>method</strong> control recolors the grid from one tradition's point of view; "All
          methods" blends them. The same clause can come out opposite under different methods — that is the
          point.</p>
        <dl className="lenses">
          {METHODS.map(([n, d]) => <div key={n}><dt>{n}</dt><dd>{d}</dd></div>)}
        </dl>

        <h2>Data & honesty</h2>
        <p>
          Clause text is public domain (parsed from a structured edition). The readings are
          machine-generated summaries of how interpretive traditions tend to read each clause, then
          aggregated — a map of tendencies, <strong>not legal advice or authoritative doctrine</strong>.
          A planned next step attaches real Supreme Court cases and 5–4 splits as evidence. "Power vs.
          liberty" and "federal vs. state" are analytic frames, not the only ways to read the text.
        </p>
        <p className="about-foot">A sibling of the Bible Passage Matrix, applying the same engine to a very different canon.</p>
      </div>
    </div>
  );
}

# Constitution Matrix

An interactive map of the U.S. Constitution as a grid of **147 clauses** in document order. Color
encodes how each clause is **commonly read** along two switchable axes — *government power ⇄
individual liberty* and *federal ⇄ state* — across nine interpretive methods (originalism,
textualism, living constitutionalism, common-law/precedent, structuralism, pragmatism,
common-good, popular constitutionalism, critical). **Descriptive, not declarative**: it maps where
interpretive pressure sits and where methods disagree, never "the one correct reading."

A sibling of the [Bible Passage Matrix](https://text-visualization.vercel.app), reusing the same
engine on a very different canon.

## Run

```bash
npm install
npm run dev      # http://localhost:5173
npm run build
```

Fully static — `public/data/*.json` is the entire runtime store; the API key is only used by the
local data-prep scripts, so **no secrets in production**.

## Data pipeline

```
data/source/hsurden_constitution.json   pinned structured Constitution (public domain)
scripts/build_structure.py  → public/data/units.json + meta.json   (147 clause units, no API)
scripts/annotate.py         → public/data/annotations.json         (LLM: per-clause lens readings)
scripts/build_data.py       → public/data/clauses.json             (merge + aggregate both axes)
```

Rebuild references and merge existing annotations offline, without an API key:

```bash
python3 -B scripts/build_structure.py
python3 -B scripts/build_data.py
npm test                   # Python 3 stdlib regression tests
```

Internal IDs describe source paragraphs and remain stable for annotation joins.
Public `ref` values use canonical article clauses and amendment sections; multiple
paragraphs may share one citation. See the [citation audit](docs/citation-audit.md)
for authoritative sources, the source snapshot, numbering rules, and regression coverage.

Each clause is scored on four independent 0–1 magnitudes per reading — **power**, **liberty**,
**federal**, **state** — from up to nine interpretive-method lenses, plus a clause type (structural,
rights, powers-grant, powers-limit, procedural, superseded). The annotator defaults to
`anthropic/claude-haiku-4.5` via OpenRouter (`.env`); a full run is ~$0.25.

## Status

Phase 1 (frames + LLM readings) is live. Phase 2 — attaching real Supreme Court cases and 5–4
vote splits as the contestation signal — is the planned enrichment.

## Limitations

The readings are machine-generated summaries of how interpretive traditions tend to read each
clause — a **map of tendencies, not legal advice or authoritative doctrine**. "Power vs. liberty"
and "federal vs. state" are analytic frames, not the only ways to read the text. No keyboard /
screen-reader support yet; built for desktop.

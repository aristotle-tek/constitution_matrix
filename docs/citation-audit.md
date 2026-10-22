# Constitutional reference audit

Audited on October 22, 2026 against `main` at
`0d860cb09599282eb50cd7442b0be802386937d4`.

All 147 generated units were checked for the article, section, and clause containing
their text. There are 68 corrected references and 79 unchanged references. Both
`public/data/units.json` and the runtime `public/data/clauses.json` carry the corrections.

## Sources

- [National Archives: original Constitution](https://www.archives.gov/founding-docs/constitution-transcript)
  supplies the article and section boundaries and original text.
- [National Archives: Bill of Rights](https://www.archives.gov/founding-docs/bill-of-rights-transcript)
  and [Amendments XI–XXVII](https://www.archives.gov/founding-docs/amendments-11-27)
  distinguish numbered amendment sections from unnumbered paragraphs.
- The Congressional Research Service's
  [Constitution Annotated, reproduced by Cornell LII](https://www.law.cornell.edu/constitution-conan)
  supplies conventional article clause numbering. The article-section pages were
  checked throughout Articles I–IV, with Articles V–VII checked against their article
  pages and the Archives transcription. Relevant examples include
  [Article I, Section 8](https://www.law.cornell.edu/constitution-conan/article-1/section-8),
  [Commerce, Clause 3](https://www.law.cornell.edu/constitution-conan/article-1/section-8/clause-3/overview-of-the-commerce-clause),
  [Necessary and Proper, Clause 18](https://www.law.cornell.edu/constitution-conan/article-1/section-8/clause-18),
  [the presidential oath, Clause 8](https://www.law.cornell.edu/constitution-conan/article-2/section-1/clause-8),
  and [Article VI's Supremacy Clause](https://www.law.cornell.edu/constitution-conan/article-6/clause-2).

## Findings and citation rules

- Article I, Section 8 has 18 enumerated clauses. The source separates the opening
  phrase into `A1.S8.P1`; it now cites the enclosing section (`Art. I, §8`).
  `A1.S8.P2` through `A1.S8.P19` cite Clauses 1–18. Commerce remains `A1.S8.P4`
  and cites `Art. I, §8, cl. 3`; Necessary and Proper remains `A1.S8.P19`
  and cites Clause 18. All 19 references in this section change.
- Article II, Section 1's oath introduction and oath itself are separate source
  paragraphs, `A2.S1.P8` and `A2.S1.P9`. Both cite Clause 8; the latter's reference
  changes. There is no Clause 9.
- Amendments XIII, XIV, XV, XVIII, XX, XXI, XXII, XXIII, XXIV, XXV, and XXVI
  have numbered sections. Their 35 source paragraphs now cite sections, using
  the section numbers embedded in the text. `AM14.P1` cites `Amend. 14, §1`.
- Source paragraphs can continue a section: `AM24.P1` and `AM24.P2` both belong
  to Section 1; `AM24.P3` belongs to Section 2. `AM25.P4` and `AM25.P5` both
  belong to Section 4. A new paragraph does not increment the section number.
- Amendments V, XII, XVII, and XIX have 13 source paragraphs in total, without
  explicit numbered sections. These now cite their enclosing amendment instead of
  assigning numeric clauses from paragraph positions. In particular, `AM5.P3`
  includes both self-incrimination and due process language, demonstrating why the
  source's paragraph count cannot define a clause count. The remaining unsectioned
  amendments already cited their enclosing amendment and remain unchanged.
- The other article references match the conventional numbering. Article VI keeps
  its three clause citations despite having no sections. Single-unit sections and
  Articles V and VII keep their enclosing section/article references.

IDs, indexes, groups, labels, text, and all annotation and aggregate values are
unchanged. A citation may cover multiple source units. The `ref` field is a display
citation, not a unique key; consumers must continue to join annotations by `id`.
This audit corrects references; it does not revise the source transcription or
machine-generated interpretations, or add Supreme Court case links.

## Reproducibility and regression coverage

The previously ignored `data/raw/hsurden_constitution.json` was absent from the
repository. The generator now uses the checked-in
`data/source/hsurden_constitution.json`, copied from
[hsurden/us-constitution at commit 87fc536](https://github.com/hsurden/us-constitution/blob/87fc536aab4b26031b24dd1bd49136dddd4cdbd0/usconstitution.full.json).
Upstream Git blob: `fdaef1ae4bfedff75eeb64c95b2eefcc854e9526`.
Before applying citation changes, this source reproduced all 147 original unit
records exactly. It is a structural input; the authoritative references above
determine the public citations.

`ARTICLE_CLAUSES` explicitly maps the audited source layout to canonical clauses
and rejects changed paragraph counts. Amendment references use explicit section
nodes when present, or carry forward the last numbered section marker in flat
source paragraphs. Missing, skipped, repeated, or out-of-range markers fail the
build. Source-layout changes require an audit and regression-fixture review;
they must not silently renumber existing IDs.

Run without network access or API credentials:

```bash
python3 -B scripts/build_structure.py
python3 -B scripts/build_data.py
python3 -B -m unittest discover -s tests -v
```

The tests cover the verified examples, the full enumerated-powers sequence, split
oath and amendment sections, unsectioned amendments, ordinary article numbering,
explicit amendment section nodes, malformed layouts, and rebuilding both generated
datasets. Fingerprints of all non-reference fields from the audited `main` commit
guard every original ID/text association and all existing interpretations and scores.
The suite is also available as `npm test`.

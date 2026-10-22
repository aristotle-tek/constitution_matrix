import contextlib
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts import build_data, build_structure


ROOT = Path(__file__).resolve().parents[1]


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def without_refs_digest(records):
    payload = [{k: v for k, v in record.items() if k != "ref"} for record in records]
    return hashlib.sha256(json.dumps(payload, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


class CitationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = load(build_structure.RAW)
        cls.units = build_structure.build_units(cls.doc)
        cls.by_id = {unit["id"]: unit for unit in cls.units}

    def test_commerce_clause_keeps_its_annotation_id(self):
        commerce = self.by_id["A1.S8.P4"]
        self.assertEqual(commerce["ref"], "Art. I, §8, cl. 3")
        self.assertTrue(commerce["text"].startswith("To regulate Commerce with foreign Nations"))

    def test_fourteenth_amendment_uses_section_one(self):
        citizenship = self.by_id["AM14.P1"]
        self.assertEqual(citizenship["ref"], "Amend. 14, §1")
        self.assertTrue(citizenship["text"].startswith("1. All persons born or naturalized"))

    def test_enumerated_powers_have_eighteen_clauses_and_an_intro(self):
        self.assertEqual(self.by_id["A1.S8.P1"]["ref"], "Art. I, §8")
        for clause in range(1, 19):
            with self.subTest(clause=clause):
                self.assertEqual(self.by_id[f"A1.S8.P{clause + 1}"]["ref"],
                                 f"Art. I, §8, cl. {clause}")
        self.assertTrue(self.by_id["A1.S8.P19"]["text"].startswith("To make all Laws"))

    def test_split_presidential_oath_shares_clause_eight(self):
        for uid in ("A2.S1.P8", "A2.S1.P9"):
            self.assertEqual(self.by_id[uid]["ref"], "Art. II, §1, cl. 8")
        self.assertTrue(self.by_id["A2.S1.P9"]["text"].startswith('"I do solemnly swear'))

    def test_sectioned_amendments_use_all_their_numbered_sections(self):
        expected = {
            13: 2, 14: 5, 15: 2, 18: 3, 20: 6, 21: 3,
            22: 2, 23: 2, 26: 2,
        }
        for amendment, count in expected.items():
            for section in range(1, count + 1):
                with self.subTest(amendment=amendment, section=section):
                    self.assertEqual(self.by_id[f"AM{amendment}.P{section}"]["ref"],
                                     f"Amend. {amendment}, §{section}")

    def test_split_amendment_sections_keep_their_number(self):
        expected = {
            "AM24.P1": "Amend. 24, §1", "AM24.P2": "Amend. 24, §1",
            "AM24.P3": "Amend. 24, §2", "AM25.P1": "Amend. 25, §1",
            "AM25.P2": "Amend. 25, §2", "AM25.P3": "Amend. 25, §3",
            "AM25.P4": "Amend. 25, §4", "AM25.P5": "Amend. 25, §4",
        }
        for uid, ref in expected.items():
            with self.subTest(uid=uid):
                self.assertEqual(self.by_id[uid]["ref"], ref)

    def test_unsectioned_amendments_do_not_invent_clause_numbers(self):
        for amendment, count in {5: 4, 12: 4, 17: 3, 19: 2}.items():
            for paragraph in range(1, count + 1):
                with self.subTest(amendment=amendment, paragraph=paragraph):
                    self.assertEqual(self.by_id[f"AM{amendment}.P{paragraph}"]["ref"],
                                     f"Amend. {amendment}")
        for amendment in (1, 2, 3, 4, 6, 7, 8, 9, 10, 11, 16, 27):
            self.assertEqual(self.by_id[f"AM{amendment}.P1"]["ref"], f"Amend. {amendment}")

    def test_ordinary_article_and_unsectioned_article_citations(self):
        expected = {
            "PREAMBLE": "Preamble", "A1.S1.P1": "Art. I, §1",
            "A1.S2.P4": "Art. I, §2, cl. 4", "A1.S9.P8": "Art. I, §9, cl. 8",
            "A2.S2.P3": "Art. II, §2, cl. 3", "A3.S3.P2": "Art. III, §3, cl. 2",
            "A4.S2.P3": "Art. IV, §2, cl. 3", "A4.S4.P1": "Art. IV, §4",
            "A5.P1": "Art. V", "A6.P1": "Art. VI, cl. 1",
            "A6.P2": "Art. VI, cl. 2", "A6.P3": "Art. VI, cl. 3", "A7.P1": "Art. VII",
        }
        for uid, ref in expected.items():
            with self.subTest(uid=uid):
                self.assertEqual(self.by_id[uid]["ref"], ref)

    def test_explicit_section_nodes_keep_source_ids_without_numbering_paragraphs(self):
        doc = {"children": [{"children": [{
            "type": "amendment", "num": "Amendment 14", "children": [{
                "type": "section", "num": "Section 2", "children": [
                    {"type": "paragraph", "content": "First fragment."},
                    {"type": "paragraph", "content": "Continuation."},
                ],
            }],
        }]}]}
        units = build_structure.build_units(doc)
        self.assertEqual([u["id"] for u in units], ["AM14.S2.P1", "AM14.S2.P2"])
        self.assertEqual([u["ref"] for u in units], ["Amend. 14, §2"] * 2)

    def test_changed_article_layout_requires_an_audit(self):
        for article, section, count in ((1, 8, 18), (2, 1, 8), (1, 2, 6)):
            with self.subTest(article=article, section=section):
                with self.assertRaisesRegex(ValueError, "layout changed"):
                    build_structure.article_references(article, section, [{}] * count)

    def test_invalid_or_missing_amendment_markers_are_rejected(self):
        examples = ["Unnumbered text", "2. Starts at two", "1. First", "1. First|3. Skips two",
                    "1. First|1. Repeats one", "1. First|2. Second|3. Extra"]
        for text in examples:
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    build_structure.amendment_references(
                        13, [{"content": p} for p in text.split("|")])
        with self.assertRaises(ValueError):
            build_structure.amendment_references(14, [{}], section=6)
        with self.assertRaises(ValueError):
            build_structure.amendment_references(5, [{}], section=1)

    def test_source_identity_and_order_match_the_original_147_records(self):
        self.assertEqual(len(self.units), 147)
        self.assertEqual(len(self.by_id), 147)
        self.assertEqual([u["index"] for u in self.units], list(range(147)))
        # Fingerprint from main at 0d860cb, excluding only the corrected ref field.
        self.assertEqual(without_refs_digest(self.units),
                         "c825f12824095eada138910e8573c071540dc52d8bcc31fb249b4fbf75ba93c7")

    def test_full_offline_pipeline_matches_committed_data_and_preserves_annotations(self):
        with tempfile.TemporaryDirectory() as temp:
            units_path = str(Path(temp) / "units.json")
            clauses_path = str(Path(temp) / "clauses.json")
            meta_path = str(Path(temp) / "meta.json")
            with contextlib.redirect_stdout(io.StringIO()):
                with patch.multiple(build_structure, OUT=units_path, META=meta_path):
                    build_structure.main()
                with patch.multiple(build_data, UNITS=units_path, OUT=clauses_path):
                    build_data.main()
            self.assertEqual(load(units_path), load(ROOT / "public/data/units.json"))
            self.assertEqual(load(meta_path), load(ROOT / "public/data/meta.json"))
            clauses = load(clauses_path)
            self.assertEqual(clauses, load(ROOT / "public/data/clauses.json"))
            self.assertEqual(without_refs_digest(clauses),
                             "ea10f2a198fe9f1533ccce1d23e4ee9b084f9fc276a0ab7596613e131e0b5257")
            annotations = {a["id"]: a for a in load(ROOT / "public/data/annotations.json")}
            self.assertEqual(set(annotations), set(self.by_id))
            for clause, unit in zip(clauses, self.units):
                with self.subTest(uid=unit["id"]):
                    self.assertEqual({k: clause[k] for k in unit}, unit)
                    for key in ("summary", "clause_type", "interpretations"):
                        self.assertEqual(clause[key], annotations[clause["id"]][key])


if __name__ == "__main__":
    unittest.main()

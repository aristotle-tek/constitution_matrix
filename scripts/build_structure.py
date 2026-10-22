"""Parse the hierarchical hsurden Constitution JSON into flat, citable clause units.

Emits public/data/units.json: an ordered list of leaf text units (preamble, article
paragraphs, amendment paragraphs) with stable IDs and grouping metadata so the grid can
lay them out like the Bible matrix (sections = the document's parts).

IDs describe source paragraphs, not canonical citation numbers. Never renumber an
ID to correct a public reference: annotations and saved selections use these IDs.

ID scheme:
  PREAMBLE
  A{art}.S{sec}.P{para}     e.g. A1.S8.P3  (Article I, Section 8, paragraph 3)
  AM{n}.S{sec}.P{para}      e.g. AM14.S1.P1 (14th Amendment, Section 1)
  AM{n}.P{para}             amendments without numbered sections
"""
from __future__ import annotations

import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import canon  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "data", "source", "hsurden_constitution.json")
OUT = os.path.join(ROOT, "public", "data", "units.json")
META = os.path.join(ROOT, "public", "data", "meta.json")

ROMAN = {1: "I", 2: "II", 3: "III", 4: "IV", 5: "V", 6: "VI", 7: "VII"}
_RVAL = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100, "D": 500, "M": 1000}

# Audited source-paragraph -> canonical-clause crosswalk. None cites the enclosing
# section/article. See docs/citation-audit.md for sources and split-text cases.
ARTICLE_CLAUSES = {
    (1, 1): (None,),
    (1, 2): (1, 2, 3, 4, 5),
    (1, 3): (1, 2, 3, 4, 5, 6, 7),
    (1, 4): (1, 2),
    (1, 5): (1, 2, 3, 4),
    (1, 6): (1, 2),
    (1, 7): (1, 2, 3),
    (1, 8): (None, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18),
    (1, 9): (1, 2, 3, 4, 5, 6, 7, 8),
    (1, 10): (1, 2, 3),
    (2, 1): (1, 2, 3, 4, 5, 6, 7, 8, 8),
    (2, 2): (1, 2, 3),
    (2, 3): (None,),
    (2, 4): (None,),
    (3, 1): (None,),
    (3, 2): (1, 2, 3),
    (3, 3): (1, 2),
    (4, 1): (None,),
    (4, 2): (1, 2, 3),
    (4, 3): (1, 2),
    (4, 4): (None,),
    (5, None): (None,),
    (6, None): (1, 2, 3),
    (7, None): (None,),
}

AMENDMENT_SECTIONS = {
    13: 2, 14: 5, 15: 2, 18: 3, 20: 6, 21: 3, 22: 2,
    23: 2, 24: 2, 25: 4, 26: 2,
}


def num_of(s):
    m = re.search(r"(\d+)", s or "")
    return int(m.group(1)) if m else None


def roman_to_int(token):
    total, prev = 0, 0
    for ch in reversed(token.upper()):
        v = _RVAL.get(ch)
        if v is None:
            return None
        total += -v if v < prev else v
        prev = max(prev, v)
    return total


def art_num(s):
    n = num_of(s)
    if n is not None:
        return n
    # extract the standalone trailing roman token (avoid the letters inside "ARTICLE")
    m = re.search(r"\b([IVXLCDM]+)\s*$", (s or "").strip(), re.IGNORECASE)
    return roman_to_int(m.group(1)) if m else None


def text_of(node):
    content = node.get("content") or ""
    if isinstance(content, list):
        content = " ".join(str(x) for x in content)
    return re.sub(r"\s+", " ", content).strip()


def article_references(article, section, paragraphs):
    base = f"Art. {ROMAN[article]}"
    if section is not None:
        base += f", §{section}"
    clauses = ARTICLE_CLAUSES.get((article, section))
    if clauses is None or len(clauses) != len(paragraphs):
        raise ValueError(f"{base}: source paragraph layout changed; audit citations before rebuilding")
    return [base + (f", cl. {clause}" if clause is not None else "") for clause in clauses]


def amendment_references(amendment, paragraphs, section=None):
    base = f"Amend. {amendment}"
    section_count = AMENDMENT_SECTIONS.get(amendment)
    if section is not None:
        if section_count is None or not 1 <= section <= section_count:
            raise ValueError(f"{base}: invalid canonical section {section}")
        return [f"{base}, §{section}"] * len(paragraphs)
    if section_count is None:
        return [base] * len(paragraphs)

    refs = []
    current = 0
    for paragraph in paragraphs:
        marker = re.match(r"^(?:Section\s+)?(\d+)\.\s+", text_of(paragraph), re.IGNORECASE)
        if marker:
            number = int(marker.group(1))
            if number != current + 1 or number > section_count:
                raise ValueError(f"{base}: unexpected section marker {number}")
            current = number
        if not current:
            raise ValueError(f"{base}: missing initial section marker")
        refs.append(f"{base}, §{current}")
    if current != section_count:
        raise ValueError(f"{base}: expected {section_count} sections, found {current}")
    return refs


def build_units(doc):
    units = []
    idx = 0

    def add(uid, group, label, ref, text):
        nonlocal idx
        if not text:
            return
        units.append({
            "id": uid, "index": idx, "group": group,
            "label": label, "ref": ref, "text": text,
        })
        idx += 1

    for part in doc.get("children", []):
        kids = part.get("children", [])
        # preamble part: a single paragraph
        if kids and kids[0].get("type") == "paragraph":
            for p in kids:
                add("PREAMBLE", "Preamble", "Preamble", "Preamble", text_of(p))
            continue
        for node in kids:
            ntype = node.get("type")
            if ntype == "article":
                an = art_num(node.get("num"))
                aroman = ROMAN.get(an, str(an))
                secs = [c for c in node.get("children", []) if c.get("type") == "section"]
                direct = [c for c in node.get("children", []) if c.get("type") == "paragraph"]
                for sec in secs:
                    sn = num_of(sec.get("num"))
                    paras = [c for c in sec.get("children", []) if c.get("type") == "paragraph"]
                    refs = article_references(an, sn, paras)
                    for pi, (p, ref) in enumerate(zip(paras, refs), 1):
                        uid = f"A{an}.S{sn}.P{pi}"
                        add(uid, "Articles", f"Article {aroman}", ref, text_of(p))
                refs = article_references(an, None, direct) if direct else []
                for pi, (p, ref) in enumerate(zip(direct, refs), 1):
                    uid = f"A{an}.P{pi}"
                    add(uid, "Articles", f"Article {aroman}", ref, text_of(p))
            elif ntype == "amendment":
                amn = num_of(node.get("num"))
                # amendment may have section children or direct paragraphs
                secs = [c for c in node.get("children", []) if c.get("type") == "section"]
                direct = [c for c in node.get("children", []) if c.get("type") == "paragraph"]
                if secs:
                    for sec in secs:
                        sn = num_of(sec.get("num"))
                        paras = [c for c in sec.get("children", []) if c.get("type") == "paragraph"]
                        refs = amendment_references(amn, paras, section=sn)
                        for pi, (p, ref) in enumerate(zip(paras, refs), 1):
                            uid = f"AM{amn}.S{sn}.P{pi}"
                            add(uid, "Amendments", f"Amendment {amn}", ref, text_of(p))
                refs = amendment_references(amn, direct) if direct else []
                for pi, (p, ref) in enumerate(zip(direct, refs), 1):
                    uid = f"AM{amn}.P{pi}"
                    add(uid, "Amendments", f"Amendment {amn}", ref, text_of(p))

    return units


def main():
    with open(RAW, encoding="utf-8") as source:
        units = build_units(json.load(source))
    with open(OUT, "w", encoding="utf-8") as output:
        json.dump(units, output, ensure_ascii=False, indent=1)
    with open(META, "w", encoding="utf-8") as output:
        json.dump(canon.meta(), output, ensure_ascii=False, indent=1)
    from collections import Counter
    g = Counter(u["group"] for u in units)
    print(f"units: {len(units)}  by group: {dict(g)}")
    print(f"sample A1.S8 (enumerated powers):")
    for u in units:
        if u["id"].startswith("A1.S8."):
            print(f"  {u['id']:10} {u['ref']:22} {u['text'][:60]}")
    print(f"size: {os.path.getsize(OUT)//1024} KB")


if __name__ == "__main__":
    main()

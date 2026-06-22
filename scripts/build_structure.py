"""Parse the hierarchical hsurden Constitution JSON into flat, citable clause units.

Emits public/data/units.json: an ordered list of leaf text units (preamble, article
paragraphs, amendment paragraphs) with stable IDs and grouping metadata so the grid can
lay them out like the Bible matrix (sections = the document's parts).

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
RAW = os.path.join(ROOT, "data", "raw", "hsurden_constitution.json")
OUT = os.path.join(ROOT, "public", "data", "units.json")
META = os.path.join(ROOT, "public", "data", "meta.json")

ROMAN = {1: "I", 2: "II", 3: "III", 4: "IV", 5: "V", 6: "VI", 7: "VII"}
_RVAL = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100, "D": 500, "M": 1000}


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


def main():
    doc = json.load(open(RAW, encoding="utf-8"))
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
                    for pi, p in enumerate(paras, 1):
                        uid = f"A{an}.S{sn}.P{pi}"
                        ref = f"Art. {aroman}, §{sn}" + (f", cl. {pi}" if len(paras) > 1 else "")
                        add(uid, "Articles", f"Article {aroman}", ref, text_of(p))
                for pi, p in enumerate(direct, 1):
                    uid = f"A{an}.P{pi}"
                    ref = f"Art. {aroman}" + (f", cl. {pi}" if len(direct) > 1 else "")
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
                        for pi, p in enumerate(paras, 1):
                            uid = f"AM{amn}.S{sn}.P{pi}"
                            ref = f"Amend. {amn}, §{sn}" + (f", cl. {pi}" if len(paras) > 1 else "")
                            add(uid, "Amendments", f"Amendment {amn}", ref, text_of(p))
                for pi, p in enumerate(direct, 1):
                    uid = f"AM{amn}.P{pi}"
                    ref = f"Amend. {amn}" + (f", cl. {pi}" if len(direct) > 1 else "")
                    add(uid, "Amendments", f"Amendment {amn}", ref, text_of(p))

    json.dump(units, open(OUT, "w"), ensure_ascii=False, indent=1)
    json.dump(canon.meta(), open(META, "w"), ensure_ascii=False, indent=1)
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

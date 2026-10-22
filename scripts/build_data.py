"""Merge clause structure + annotations into public/data/clauses.json (the runtime store).

Each record: structure (id, group, label, ref, text), summary, clause_type, full
interpretations, and precomputed aggregates for BOTH axis-pairs (power/liberty, federal/state):
signed score, confidence, conflict (credible-lens spread), and duality flag.
"""
from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import canon  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(ROOT, "public", "data")
UNITS = os.path.join(OUT_DIR, "units.json")
ANN = os.path.join(OUT_DIR, "annotations.json")
OUT = os.path.join(OUT_DIR, "clauses.json")

CRED = 0.6


def aggregate(interps, pos, neg):
    if not interps:
        return None
    w = sum(i["confidence"] for i in interps) or 1e-9
    p = sum(i[pos] * i["confidence"] for i in interps) / w
    n = sum(i[neg] * i["confidence"] for i in interps) / w
    conf = sum(i["confidence"] for i in interps) / len(interps)
    per_lens = {}
    for i in interps:
        per_lens.setdefault(i["lens"], []).append(i)
    signed_by_lens = []
    for grp in per_lens.values():
        gw = sum(g["confidence"] for g in grp) or 1e-9
        gp = sum(g[pos] * g["confidence"] for g in grp) / gw
        gn = sum(g[neg] * g["confidence"] for g in grp) / gw
        if max(g["confidence"] for g in grp) >= CRED:
            signed_by_lens.append(gp - gn)
    conflict = (max(signed_by_lens) - min(signed_by_lens)) if len(signed_by_lens) > 1 else 0.0
    duality = 1 if any(i[pos] >= 0.6 and i[neg] >= 0.6 for i in interps) else 0
    return {"signed": round(p - n, 3), "conf": round(conf, 3),
            "conflict": round(conflict, 3), "duality": duality}


def main():
    with open(UNITS, encoding="utf-8") as source:
        units = json.load(source)
    with open(ANN, encoding="utf-8") as source:
        ann = {a["id"]: a for a in json.load(source)}

    out = []
    for u in units:
        a = ann.get(u["id"])
        rec = dict(u)
        if a:
            interps = a["interpretations"]
            rec["summary"] = a.get("summary", "")
            rec["clause_type"] = a.get("clause_type", "structural")
            rec["interpretations"] = interps
            rec["agg"] = {
                "pl": aggregate(interps, "liberty", "power"),
                "fs": aggregate(interps, "federal", "state"),
            }
        else:
            rec["summary"] = ""
            rec["clause_type"] = "structural"
            rec["interpretations"] = []
            rec["agg"] = {"pl": None, "fs": None}
        out.append(rec)

    with open(OUT, "w", encoding="utf-8") as output:
        json.dump(out, output, ensure_ascii=False)
    annotated = sum(1 for r in out if r["interpretations"])
    from collections import Counter
    ct = Counter(r["clause_type"] for r in out if r["interpretations"])
    print(f"clauses.json: {len(out)} units, {annotated} annotated")
    print(f"clause types: {dict(ct)}")
    print(f"size: {os.path.getsize(OUT)//1024} KB")
    # sanity: marquee clauses
    by = {r["id"]: r for r in out}
    for cid, name in [("A1.S8.P4", "Commerce"), ("A1.S8.P19", "Necessary&Proper"), ("AM2.P1", "2nd Amend"), ("AM14.P1", "14th §1")]:
        r = by.get(cid)
        if r and r["agg"]["pl"]:
            print(f"  {name:16} {cid:12} pl_signed={r['agg']['pl']['signed']:+.2f} "
                  f"fs_signed={r['agg']['fs']['signed']:+.2f} conflict_pl={r['agg']['pl']['conflict']:.2f}")


if __name__ == "__main__":
    main()

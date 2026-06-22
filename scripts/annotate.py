"""Annotate Constitution clauses along two axis-pairs from interpretive-method lenses.

Per clause: a neutral summary, a clause_type, and 1-4 lens readings, each scoring
power/liberty/federal/state (0..1) with themes + rationale. Resumable cache per batch.
Writes data/cache/<batch>.json then merges to public/data/annotations.json.

Usage: python3 scripts/annotate.py [--smoke] [--batch 10] [--workers 6]
Env: OPENROUTER_API_KEY (.env), MODEL (default anthropic/claude-haiku-4.5).
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import canon  # noqa: E402
import llm  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UNITS = os.path.join(ROOT, "public", "data", "units.json")
CACHE = os.path.join(ROOT, "data", "cache")
OUT = os.path.join(ROOT, "public", "data", "annotations.json")
MODEL = os.getenv("MODEL", "anthropic/claude-haiku-4.5")

SYSTEM = (
    "You analyze how a clause of the U.S. Constitution is COMMONLY READ by different "
    "interpretive traditions. You describe scholarly/judicial reading traditions, NOT your own "
    "view of the correct answer. Return ONLY JSON."
)


def build_prompt(units):
    return f"""{SYSTEM}

For each clause below, return an object with: a neutral <=25-word summary; a clause_type from
{canon.CLAUSE_TYPES}; and 1-4 interpretations from DIFFERENT lenses where readings meaningfully
differ (only include lenses with a notable reading; a clause may have just one).

Each interpretation scores four independent 0.0-1.0 magnitudes describing what the reading
foregrounds:
  power   = expands/centralizes GOVERNMENT power (federal authority, executive, state coercion)
  liberty = protects INDIVIDUAL liberty / limits government
  federal = empowers the NATIONAL government vs the states
  state   = reserves authority to the STATES / state sovereignty
plus: lens (one of {canon.LENSES}), confidence 0-1, themes (only from {canon.THEMES}),
and a <=40-word rationale.

CALIBRATION: only score a magnitude high if the reading genuinely foregrounds it; many clauses
are mostly structural/procedural and score low on liberty. Do not force a lens or inflate scores.

Return {{"clauses":[{{"id","summary","clause_type","interpretations":[
  {{"lens","power","liberty","federal","state","confidence","themes","rationale"}}]}}]}}

CLAUSES:
{json.dumps([{"id": u["id"], "ref": u["ref"], "text": u["text"]} for u in units], ensure_ascii=False)}
"""


def clamp(x):
    try:
        return max(0.0, min(1.0, float(x)))
    except (TypeError, ValueError):
        return 0.0


def validate(raw, valid_ids):
    out = []
    for c in raw.get("clauses", []) if isinstance(raw, dict) else []:
        if not isinstance(c, dict) or c.get("id") not in valid_ids:
            continue
        ctype = c.get("clause_type") if c.get("clause_type") in canon.ALL_CLAUSE_TYPES else "structural"
        interps = []
        for it in c.get("interpretations", []) or []:
            if not isinstance(it, dict) or it.get("lens") not in canon.ALL_LENSES:
                continue
            themes = [t for t in (it.get("themes") or []) if t in canon.ALL_THEMES]
            interps.append({
                "lens": it["lens"],
                "power": clamp(it.get("power")), "liberty": clamp(it.get("liberty")),
                "federal": clamp(it.get("federal")), "state": clamp(it.get("state")),
                "confidence": clamp(it.get("confidence")),
                "themes": themes, "rationale": str(it.get("rationale", ""))[:400],
            })
        if not interps:
            continue
        out.append({
            "id": c["id"], "summary": str(c.get("summary", ""))[:300],
            "clause_type": ctype, "interpretations": interps,
        })
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--batch", type=int, default=8)
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--model", default=MODEL)
    ap.add_argument("--provider", default="openrouter")
    args = ap.parse_args()

    os.makedirs(CACHE, exist_ok=True)
    provider = llm.build_provider(args.provider)
    units = json.load(open(UNITS, encoding="utf-8"))
    batches = [units[i:i + args.batch] for i in range(0, len(units), args.batch)]
    if args.smoke:
        batches = batches[:1]

    pending = [(bi, b) for bi, b in enumerate(batches)
               if args.smoke or not os.path.exists(os.path.join(CACHE, f"b{bi:03d}.json"))]
    print(f"{len(pending)} batches (model={args.model})", flush=True)
    lock = threading.Lock()
    state = {"in": 0, "out": 0, "ok": 0, "skip": 0}

    def work(item):
        bi, b = item
        ids = {u["id"] for u in b}
        try:
            text, usage = provider.generate(build_prompt(b), model=args.model, temperature=0.2,
                                            max_output_tokens=8000, json_mode=True, max_retries=3)
            cleaned = validate(llm.extract_json_object(text), ids)
        except Exception as exc:  # noqa: BLE001
            with lock:
                state["skip"] += 1
            print(f"[skip] batch {bi}: {exc}", file=sys.stderr, flush=True)
            return
        with lock:
            state["in"] += usage.get("prompt_tokens", 0)
            state["out"] += usage.get("completion_tokens", 0)
            state["ok"] += 1
        if args.smoke:
            print(json.dumps(cleaned[:3], indent=2, ensure_ascii=False))
        else:
            json.dump({"clauses": cleaned}, open(os.path.join(CACHE, f"b{bi:03d}.json"), "w"), ensure_ascii=False)

    t0 = time.time()
    with ThreadPoolExecutor(max_workers=args.workers) as ex:
        list(ex.map(work, pending))

    if not args.smoke:
        merged = {}
        for fn in sorted(os.listdir(CACHE)):
            if fn.endswith(".json"):
                for c in json.load(open(os.path.join(CACHE, fn), encoding="utf-8")).get("clauses", []):
                    merged[c["id"]] = c
        json.dump(list(merged.values()), open(OUT, "w"), ensure_ascii=False)
        print(f"merged {len(merged)} clauses -> annotations.json")
    print(f"{state['ok']} ok, {state['skip']} skipped, {time.time()-t0:.0f}s, "
          f"tokens in={state['in']} out={state['out']}")


if __name__ == "__main__":
    main()

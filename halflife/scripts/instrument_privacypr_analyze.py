# -*- coding: utf-8 -*-
"""Instrument-use case study, analysis of PrivacyPR (Zenodo 23744764): deposited judgments (gemini-2.5-flash-lite) against a re-run on the same
model and a run on gemini-3.5-flash-lite, for the 296 sampled pull requests whose diffs matched the deposited digests.
Intervals: percentile bootstrap over pull requests (2,000 draws, seed 1)."""
import csv, io, json, random, sys
from pathlib import Path
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
ROOT = Path(__file__).resolve().parents[2]
M = ["gemini-2.5-flash-lite", "gemini-3.5-flash-lite"]
runs = {}
for m in M:
    p = ROOT / f"halflife/runs/instrument_use/23744764_{m}/labels.csv"
    if p.exists():
        runs[m] = {r["id"]: r for r in csv.DictReader(open(p, encoding="utf-8"))}
b = lambda v: {"True": True, "False": False}.get(v)
res = {}
any_run = next(iter(runs.values()))


def val(src, i, field):
    if src == "deposit":
        r = any_run[i]; pre = "dep_"
    else:
        r = runs[src][i]; pre = "new_"
    if field == "privacy":
        return b(r[pre + "privacy"])
    if field == "fix5":        # the deposit's own selection rule for candidate fixes: privacy fix with confidence 5
        return b(r[pre + "privacy"]) is True and r[pre + "conf"] in ("5", "5.0")
    return r[pre + field]


def ci(ids, fn, B=2000):
    rng = random.Random(1); v = sorted(fn([rng.choice(ids) for _ in ids]) for _ in range(B))
    return round(v[int(.025 * B)], 1), round(v[int(.975 * B) - 1], 1)


for m in runs:
    n = len(runs[m]); ok = [i for i in runs[m] if b(runs[m][i]["new_privacy"]) is not None]
    res[f"parsed | {m}"] = [len(ok), n]; print(m, "usable answers", len(ok), "of", n)
ids = [i for i in any_run if all(b(runs[m][i]["new_privacy"]) is not None for m in runs)]
print("pull requests with an answer in every run:", len(ids))
comps = [("deposit", m) for m in runs] + ([tuple(M)] if len(runs) == 2 else [])
for field, name in (("privacy", "is_privacy_related"), ("fix5", "confidence-5 privacy fix")):
    for a, c in comps:
        f = lambda s: 100 * sum(val(a, i, field) != val(c, i, field) for i in s) / len(s)
        lo, hi = ci(ids, f)
        res[f"{name} | {a} vs {c}"] = {"changed_pct": round(f(ids), 1), "ci95": [lo, hi], "n": len(ids)}
        print(f"  {name:<26} {a:>22} vs {c:<22} changed {f(ids):5.1f}% [{lo}, {hi}]")
    sh = {s: round(100 * sum(val(s, i, field) is True for i in ids) / len(ids), 1) for s in ["deposit"] + list(runs)}
    res[f"{name} | share true"] = sh; print("  share true, %:", sh)
for a, c in comps:
    both = [i for i in ids if val(a, i, "privacy") is True and val(c, i, "privacy") is True]
    if both:
        w = round(100 * sum(val(a, i, "where") != val(c, i, "where") for i in both) / len(both), 1)
        t = round(100 * sum(val(a, i, "fix_type") != val(c, i, "fix_type") for i in both) / len(both), 1)
        res[f"among fixes in both | {a} vs {c}"] = {"n": len(both), "where_changed_pct": w, "fix_type_set_changed_pct": t}
        print(f"  both call it a fix (n={len(both)}): {a} vs {c}: where_is_the_fix changed {w}%, fix_type set changed {t}%")
json.dump(res, open(ROOT / "halflife/data/instrument_use/privacypr_23744764_results.json", "w", encoding="utf-8"), indent=1)

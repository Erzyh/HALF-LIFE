# -*- coding: utf-8 -*-
"""Instrument-use case study, analysis of the restaurant reviews (Zenodo 22061933): deposited labels (claude-sonnet-4-6) against a re-run on the
same model and a run on claude-sonnet-5-6, per review; label shares; the two figures of the deposit recomputed
(share of positive reviews by aspect; complaint themes among negative Service reviews).
Intervals: percentile bootstrap over the 30-review calls (2,000 draws, seed 1)."""
import csv, io, json, random, sys
from collections import Counter, defaultdict
from pathlib import Path
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
ROOT = Path(__file__).resolve().parents[2]
dep = {r["review_id"]: r for r in csv.DictReader(open(ROOT / "halflife/external/instrument_deposits/22061933/full_annotated_dataset_8671.csv", encoding="utf-8-sig"))}
runs = {}
for m in ("claude-sonnet-4-6", "claude-sonnet-5-6"):
    p = ROOT / f"halflife/runs/instrument_use/22061933_{m}/labels.csv"
    if p.exists():
        runs[m] = {r["review_id"]: r for r in csv.DictReader(open(p, encoding="utf-8"))}
F = [("Theme", "theme"), ("Aspect", "aspect"), ("Sentiment", "sentiment")]


def kappa(pairs):
    n = len(pairs); po = sum(a == b for a, b in pairs) / n
    ca, cb = Counter(a for a, _ in pairs), Counter(b for _, b in pairs)
    pe = sum(ca[k] * cb.get(k, 0) for k in ca) / n / n
    return (po - pe) / (1 - pe) if pe < 1 else 1.0


def boot(ids, batch_of, fn, B=2000):
    by = defaultdict(list)
    for i in ids:
        by[batch_of[i]].append(i)
    keys = sorted(by); rng = random.Random(1); vals = []
    for _ in range(B):
        s = [i for k in (rng.choice(keys) for _ in keys) for i in by[k]]
        vals.append(fn(s))
    vals.sort()
    return vals[int(0.025 * B)], vals[int(0.975 * B) - 1]


res = {"n_deposit": len(dep)}
comps = [("deposit", m) for m in runs] + ([("claude-sonnet-4-6", "claude-sonnet-5-6")] if len(runs) == 2 else [])
get = lambda src, i, F_: dep[i][F_[0]] if src == "deposit" else runs[src][i][F_[1]]
for a, b in comps:
    ids = [i for i in dep if all(s == "deposit" or i in runs[s] for s in (a, b))]
    batch_of = {i: runs[b][i]["batch"] for i in ids}
    for Fd in F:
        dis = lambda s: 100 * sum(get(a, i, Fd) != get(b, i, Fd) for i in s) / len(s)
        lo, hi = boot(ids, batch_of, dis)
        k = kappa([(get(a, i, Fd), get(b, i, Fd)) for i in ids])
        res[f"{a} vs {b} | {Fd[0]}"] = {"n": len(ids), "changed_pct": round(dis(ids), 2), "ci95": [round(lo, 2), round(hi, 2)], "kappa": round(k, 3)}
        print(f"{a:>18} vs {b:<18} {Fd[0]:<9} n={len(ids)} changed {dis(ids):5.2f}% [{lo:.2f}, {hi:.2f}]  kappa {k:.3f}")
srcs = ["deposit"] + list(runs)
common = [i for i in dep if all(i in runs[m] for m in runs)]
print("\nreviews in all sources:", len(common))
print("\nShare of positive reviews by aspect (figure 1 of the deposit), %")
for asp in ("Food", "Service", "Price"):
    row = {}
    for s in srcs:
        sel = [i for i in common if get(s, i, F[1]) == asp]
        row[s] = (round(100 * sum(get(s, i, F[2]) == "Positive" for i in sel) / max(1, len(sel)), 1), len(sel))
    res[f"positive share | {asp}"] = row; print(f"  {asp:<8}", row)
print("\nComplaint themes among negative Service reviews (figure 2 of the deposit), %")
tab = {}
for s in srcs:
    sel = [i for i in common if get(s, i, F[1]) == "Service" and get(s, i, F[2]) == "Negative"]
    c = Counter(get(s, i, F[0]) for i in sel)
    tab[s] = {k: round(100 * v / len(sel), 1) for k, v in c.most_common()}; tab[s]["_n"] = len(sel)
themes = [k for k in tab["deposit"] if k != "_n"]
for t in themes:
    print(f"  {t:<30}", {s: tab[s].get(t, 0.0) for s in srcs})
print("  n", {s: tab[s]["_n"] for s in srcs}, "| rank order", {s: [k for k in tab[s] if k != "_n"][:4] for s in srcs})
res["negative service themes"] = tab
print("\nTheme shares over all reviews, %")
for t in sorted({dep[i]["Theme"] for i in common}):
    row = {s: round(100 * sum(get(s, i, F[0]) == t for i in common) / len(common), 1) for s in srcs}
    res[f"theme share | {t}"] = row; print(f"  {t:<30}", row)
json.dump(res, open(ROOT / "halflife/data/instrument_use/restaurant_22061933_results.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)

# -*- coding: utf-8 -*-
"""Instrument-use case study, restaurant reviews (Zenodo 22061933): how much of a label depends on the call it was sent in.
All passes use claude-sonnet-4-6 and the deposited request on the same 1,171 reviews (40 calls of the file-order grouping):
P1, P2 = file-order grouping, two independent passes; RO = same calls, order inside each call shuffled;
G7, G11, G12, G13 = four random regroupings; SG = 120 of the reviews sent one per call.
Intervals: percentile bootstrap over reviews (2,000 draws, seed 1)."""
import csv, io, itertools, json, random, sys
from pathlib import Path
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
ROOT = Path(__file__).resolve().parents[2]
R = ROOT / "halflife/runs/instrument_use"
L = lambda tag: {r["review_id"]: r for r in csv.DictReader(open(R / f"22061933_claude-sonnet-4-6{tag}" / "labels.csv", encoding="utf-8"))}
P = {"P1": L(""), "P2": L("_r2"), "RO": L("_reorder"), "G7": L("_shuffled"), "G11": L("_shuf11"), "G12": L("_shuf12"), "G13": L("_shuf13"), "SG": L("_single")}
ids = sorted(P["P2"]); assert all(set(P[k]) >= set(ids) for k in ("P1", "RO", "G7", "G11", "G12", "G13"))
sg = sorted(P["SG"])
GROUPINGS = ["P1", "G7", "G11", "G12", "G13"]
res = {"n": len(ids), "n_single": len(sg)}


def ci(pop, fn, B=2000):
    rng = random.Random(1); v = sorted(fn([rng.choice(pop) for _ in pop]) for _ in range(B))
    return [round(v[int(.025 * B)], 2), round(v[int(.975 * B) - 1], 2)]


for f in ("theme", "aspect", "sentiment"):
    d = lambda a, b, s: 100 * sum(P[a][i][f] != P[b][i][f] for i in s) / len(s)
    pairs = list(itertools.combinations(GROUPINGS, 2))
    mp = lambda s: sum(d(a, b, s) for a, b in pairs) / len(pairs)
    row = {
        "same calls, two passes": [round(d("P1", "P2", ids), 2), ci(ids, lambda s: d("P1", "P2", s))],
        "same calls, order inside shuffled": [round((d("P1", "RO", ids) + d("P2", "RO", ids)) / 2, 2), ci(ids, lambda s: (d("P1", "RO", s) + d("P2", "RO", s)) / 2)],
        "regrouped at random (mean of 10 pairs of 5 groupings)": [round(mp(ids), 2), ci(ids, mp, B=500)],
        "regrouped: range over pairs": [round(min(d(a, b, ids) for a, b in pairs), 2), round(max(d(a, b, ids) for a, b in pairs), 2)],
        "one review per call vs a 30-review call (mean of 5 groupings)": [round(sum(d("SG", g, sg) for g in GROUPINGS) / 5, 2),
                                                                         ci(sg, lambda s: sum(d("SG", g, s) for g in GROUPINGS) / 5)],
        "reviews whose label is not the same in all 5 groupings": [round(100 * sum(len({P[g][i][f] for g in GROUPINGS}) > 1 for i in ids) / len(ids), 2),
                                                                  ci(ids, lambda s: 100 * sum(len({P[g][i][f] for g in GROUPINGS}) > 1 for i in s) / len(s))],
    }
    res[f] = row
    print(f.upper())
    for k, v in row.items():
        print(f"   {k:<62} {v[0]:>6}  {v[1]}")
json.dump(res, open(ROOT / "halflife/data/instrument_use/restaurant_22061933_grouping.json", "w", encoding="utf-8"), indent=1)

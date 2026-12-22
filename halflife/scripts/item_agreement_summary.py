# -*- coding: utf-8 -*-
"""Summary of data/instrument_use/item_agreement.csv -> data/instrument_use/item_agreement_summary_raw.csv (printed as well);
scripts/instrument_use_tables.py turns it into Supplementary Table 50."""
import csv, sys, io, statistics as st
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
rows = list(csv.DictReader(open(ROOT / "halflife/data/instrument_use/item_agreement.csv", encoding="utf-8-sig")))
f = lambda r, k: float(r[k]) if r[k] not in ("", None) else None
out = []
def line(label, rs):
    if not rs:
        return
    fl = [f(r, "flip_pct") for r in rs]; fo = [f(r, "floor_pct") for r in rs if f(r, "floor_pct") is not None]
    sh = [abs(f(r, "max_share_shift_pts")) for r in rs]
    d = {"group": label, "papers": len(rs), "median_flip_pct": round(st.median(fl), 1),
         "iqr_flip": f"{round(st.quantiles(fl, n=4)[0],1)}-{round(st.quantiles(fl, n=4)[2],1)}" if len(fl) > 3 else "",
         "median_floor_pct": round(st.median(fo), 1) if fo else "", "flip_over_10pct": sum(x > 10 for x in fl), "flip_over_20pct": sum(x > 20 for x in fl),
         "median_max_share_shift_pts": round(st.median(sh), 1), "share_shift_over_5pts": sum(x > 5 for x in sh), "share_shift_over_10pts": sum(x > 10 for x in sh)}
    out.append(d); print(d)
for arm in ("designated replacement", "gpt-4.1", "Llama 3.3 70B", "Gemini 3.8 Flash"):
    rs = [r for r in rows if r["arm"] == arm]
    line(arm + ": all", rs)
    line(arm + ": aggregate reproduced vs baseline", [r for r in rs if r["class_vs_baseline"] == "재현"])
    line(arm + ": aggregate deviated vs baseline", [r for r in rs if r["class_vs_baseline"] == "편차"])
    line(arm + ": few unparsed (<5% of items)", [r for r in rs if int(r["unparsed_successor"]) < 0.05 * int(r["n_items"])])
with open(ROOT / "halflife/data/instrument_use/item_agreement_summary_raw.csv", "w", newline="", encoding="utf-8-sig") as fh:
    w = csv.DictWriter(fh, fieldnames=list(out[0].keys())); w.writeheader(); w.writerows(out)
print("\nper paper, designated replacement:")
for r in sorted([r for r in rows if r["arm"] == "designated replacement"], key=lambda r: -f(r, "flip_pct")):
    print(f"  {r['wid']} n={r['n_items']:>5} flip {r['flip_pct']:>5}% floor {r['floor_pct'] or '-':>5} share shift {r['max_share_shift_pts']:>6} ({r['label_most_shifted'][:14]}) unparsed {r['unparsed_successor']:>4} agg {r['delta_vs_baseline_pts']:>7} {r['title'][:46]}")

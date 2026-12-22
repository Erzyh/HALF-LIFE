"""Supplementary Tables S50-S52: item-level agreement, the inspection of deposits, and the two instrument-use cases.

Reads data/instrument_use/:
  item_agreement_summary_raw.csv     per successor condition and subset (from the archived calls of the main study)
  deposit_inspection.csv             one row per Zenodo deposit inspected on 22 December 2026
  restaurant_22061933_results.json, restaurant_22061933_grouping.json, privacypr_23744764_results.json
Writes data/item_agreement_summary.csv (S50), data/instrument_deposit_inspection.csv (S51) and
data/instrument_use_change_rates.csv (S52), which scripts/supp_tables.py turns into the tables.
Usage: python scripts/instrument_use_tables.py
"""
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "data" / "instrument_use"
O, N = "claude-sonnet-4-6", "claude-sonnet-5-6"
GA, GB = "gemini-2.5-flash-lite", "gemini-3.5-flash-lite"


def s50():
    d = pd.read_csv(D / "item_agreement_summary_raw.csv", encoding="utf-8-sig")
    d[["condition", "papers_included"]] = d["group"].str.split(": ", n=1, expand=True)
    d["papers_included"] = d["papers_included"].replace({
        "all": "all matched papers",
        "aggregate reproduced vs baseline": "aggregate score in the reproduced class against the original-model run",
        "aggregate deviated vs baseline": "aggregate score in the deviated class against the original-model run",
        "few unparsed (<5% of items)": "under 5% of items unparsed"})
    out = d.rename(columns={"median_flip_pct": "items_changed_median_pct", "iqr_flip": "items_changed_iqr",
                            "median_floor_pct": "same_model_repeat_median_pct", "flip_over_10pct": "papers_over_10pct_changed",
                            "flip_over_20pct": "papers_over_20pct_changed", "median_max_share_shift_pts": "largest_label_share_shift_median_pts",
                            "share_shift_over_5pts": "papers_share_shift_over_5pts", "share_shift_over_10pts": "papers_share_shift_over_10pts"})
    cols = ["condition", "papers_included", "papers", "items_changed_median_pct", "items_changed_iqr", "same_model_repeat_median_pct",
            "papers_over_10pct_changed", "papers_over_20pct_changed", "largest_label_share_shift_median_pts",
            "papers_share_shift_over_5pts", "papers_share_shift_over_10pts"]
    out[cols].to_csv(ROOT / "data" / "item_agreement_summary.csv", index=False, encoding="utf-8-sig")
    return len(out)


def s51():
    d = pd.read_csv(D / "deposit_inspection.csv", encoding="utf-8-sig", dtype=str).fillna("")
    d = d.rename(columns={"zenodo_id": "zenodo_record", "model_status_2026-12-22": "model_status_on_2026-12-22"})
    d["zenodo_record"] = "record " + d["zenodo_record"]          # an identifier, not a number to be grouped by thousands
    d["verdict"] = d["verdict"].replace({"pending": "not downloaded"})
    d.to_csv(ROOT / "data" / "instrument_deposit_inspection.csv", index=False, encoding="utf-8-sig")
    return len(d)


def s52():
    R = json.load(open(D / "restaurant_22061933_results.json", encoding="utf-8"))
    G = json.load(open(D / "restaurant_22061933_grouping.json", encoding="utf-8"))
    P = json.load(open(D / "privacypr_23744764_results.json", encoding="utf-8"))
    rows = []
    rest = "restaurant reviews (Zenodo 22061933)"
    controls = [("same calls, sent twice", "same calls, two passes", G["n"]),
                ("same calls, order of the 30 reviews inside each call shuffled", "same calls, order inside shuffled", G["n"]),
                ("same reviews regrouped into other calls (mean of the 10 pairs of 5 groupings)", "regrouped at random (mean of 10 pairs of 5 groupings)", G["n"]),
                ("one review per call against a 30-review call (mean of 5 groupings)", "one review per call vs a 30-review call (mean of 5 groupings)", G["n_single"]),
                ("label not the same in all 5 groupings", "reviews whose label is not the same in all 5 groupings", G["n"])]
    for lab in ("theme", "aspect", "sentiment"):
        for name, key, n in controls:
            v, ci = G[lab][key]
            rows.append([rest, "Claude Sonnet 4.6 controls", name, lab, n, v, f"{ci[0]}-{ci[1]}", ""])
        lo, hi = G[lab]["regrouped: range over pairs"]
        rows.append([rest, "Claude Sonnet 4.6 controls", "same reviews regrouped: lowest and highest of the 10 pairs", lab, G["n"], "", f"{lo}-{hi}", ""])
    for name, key in (("deposited labels against a Claude Sonnet 4.6 re-run", f"deposit vs {O}"),
                      ("Claude Sonnet 4.6 against Claude Sonnet 5.6, identical calls", f"{O} vs {N}"),
                      ("deposited labels against Claude Sonnet 5.6", f"deposit vs {N}")):
        for lab in ("Theme", "Aspect", "Sentiment"):
            r = R[f"{key} | {lab}"]
            rows.append([rest, "all reviews", name, lab.lower(), r["n"], r["changed_pct"], f"{r['ci95'][0]}-{r['ci95'][1]}", r["kappa"]])
    pr = "pull-request judge (PrivacyPR, Zenodo 23744764)"
    for name, key in (("deposited judgments against a Gemini 2.5 Flash-Lite re-run", f"deposit vs {GA}"),
                      ("deposited judgments against Gemini 3.5 Flash-Lite", f"deposit vs {GB}"),
                      ("Gemini 2.5 Flash-Lite against Gemini 3.5 Flash-Lite", f"{GA} vs {GB}")):
        for lab, k in (("is_privacy_related", "is_privacy_related"), ("privacy fix at confidence 5", "confidence-5 privacy fix")):
            r = P[f"{k} | {key}"]
            rows.append([pr, "sampled pull requests", name, lab, r["n"], r["changed_pct"], f"{r['ci95'][0]}-{r['ci95'][1]}", ""])
        a = P[f"among fixes in both | {key}"]
        rows.append([pr, "judged a fix in both", name, "where_is_the_fix", a["n"], a["where_changed_pct"], "", ""])
        rows.append([pr, "judged a fix in both", name, "fix_type (set of types)", a["n"], a["fix_type_set_changed_pct"], "", ""])
    out = pd.DataFrame(rows, columns=["deposit", "set", "comparison", "label", "n", "changed_pct", "ci95", "cohen_kappa"])
    out.to_csv(ROOT / "data" / "instrument_use_change_rates.csv", index=False, encoding="utf-8-sig")
    return len(out)


if __name__ == "__main__":
    print("S50 rows", s50(), "| S51 rows", s51(), "| S52 rows", s52())

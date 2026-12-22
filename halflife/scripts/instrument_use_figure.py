"""Figure of the two instrument-use cases: deposited language-model labels re-coded on the original model and on a newer one.

a, restaurant reviews (Zenodo 22061933, Claude Sonnet 4.6): share of theme labels that change, by what was varied.
b, the same deposit: shares reported from the labels under the deposited labels, a same-model re-run and Claude Sonnet 5.6.
c, pull-request judge (Zenodo 23744764, Gemini 2.5 Flash-Lite): share of judgments that differ from the deposited ones.

Reads data/instrument_use/*.json (written by _after_ncm/scripts/s1_restaurant_analyze.py, s1_restaurant_grouping.py and
s1_privacypr_analyze.py from the archived calls of 22 December 2026).
Writes figures/instrument_use_cases.png and data/instrument_use_figure.csv (the plotted values).
Usage: python scripts/instrument_use_figure.py
"""
import csv
import json
from pathlib import Path

import figstyle as fs

fs.apply()
import matplotlib.pyplot as plt  # noqa: E402
from figutil import savefig  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "data" / "instrument_use"
O, N = "claude-sonnet-4-6", "claude-sonnet-5-6"
GA, GB = "gemini-2.5-flash-lite", "gemini-3.5-flash-lite"


def main():
    R = json.load(open(D / "restaurant_22061933_results.json", encoding="utf-8"))
    G = json.load(open(D / "restaurant_22061933_grouping.json", encoding="utf-8"))
    P = json.load(open(D / "privacypr_23744764_results.json", encoding="utf-8"))
    out = []

    fig = plt.figure(figsize=(7.2, 5.4))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.0, 0.82], width_ratios=[1.08, 1], hspace=0.6, wspace=0.62,
                          left=0.265, right=0.975, top=0.955, bottom=0.125)

    # a: what moves a theme label
    ax = fig.add_subplot(gs[0, :])
    g = G["theme"]
    dep, mod = R[f"deposit vs {O} | Theme"], R[f"{O} vs {N} | Theme"]
    rows = [("same calls, sent twice", g["same calls, two passes"], fs.GREY, G["n"]),
            ("same calls, order inside each call shuffled", g["same calls, order inside shuffled"], fs.GREY, G["n"]),
            ("same reviews, regrouped into other calls", g["regrouped at random (mean of 10 pairs of 5 groupings)"], fs.BLUE, G["n"]),
            ("one review per call instead of 30", g["one review per call vs a 30-review call (mean of 5 groupings)"], fs.BLUE, G["n_single"]),
            ("deposited labels vs re-run", [dep["changed_pct"], dep["ci95"]], fs.DARK, dep["n"]),
            ("Sonnet 4.6 vs Sonnet 5.6, same calls", [mod["changed_pct"], mod["ci95"]], fs.RED, mod["n"])]
    for y, (lab, (v, c), col, n) in enumerate(rows):
        ax.plot(c, [y, y], color=col, lw=2.4, solid_capstyle="butt", alpha=0.85)
        ax.plot(v, y, "o", color=col, ms=5, mec=fs.DARK, mew=0.5)
        ax.text(max(c) + 0.7, y, f"{v:.1f}%", va="center", fontsize=7, color=fs.DARK)
        out.append(["a", lab, "theme label changed, % of reviews", n, v, c[0], c[1]])
    lo, hi = g["regrouped: range over pairs"]
    ax.plot([lo, hi], [2.28, 2.28], color=fs.BLUE_LIGHT, lw=1.0)   # range of the ten pairs of groupings
    out.append(["a", "same reviews, regrouped into other calls: range of the ten pairs", "theme label changed, % of reviews", G["n"], "", lo, hi])
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels([f"{r[0]}\n(n = {r[3]:,})" for r in rows])
    ax.invert_yaxis()
    ax.axhline(3.5, color="#DDDDDD", lw=0.5)
    ax.set_xlim(0, 32)
    ax.set_xlabel("reviews whose theme label changes (%)")
    ax.set_title("restaurant reviews: theme label, one of ten")
    fs.panel(ax, "a", x=-0.34)

    # b: quantities reported from the labels
    ax = fig.add_subplot(gs[1, 0])
    srcs = [("deposit", "deposited labels", fs.DARK, "s"), (O, "Sonnet 4.6, re-run", fs.GREY, "o"), (N, "Sonnet 5.6", fs.RED, "o")]
    neg = R["negative service themes"]
    items = [("theme share: Food Quality", {s: R["theme share | Food Quality"][s] for s, *_ in srcs}),
             ("theme share: General / Non-specific", {s: R["theme share | General / Non-specific"][s] for s, *_ in srcs}),
             ("positive share, Service reviews", {s: R["positive share | Service"][s][0] for s, *_ in srcs}),
             ("negative Service: Staff Conduct", {s: neg[s]["Staff Conduct"] for s, *_ in srcs}),
             ("negative Service: Cleanliness / Ambiance", {s: neg[s]["Cleanliness / Ambiance"] for s, *_ in srcs})]
    for y, (lab, vals) in enumerate(items):
        xs = [vals[s] for s, *_ in srcs]
        ax.plot([min(xs), max(xs)], [y, y], color="#CCCCCC", lw=0.8, zorder=1)
        for s, slab, col, mk in srcs:
            ax.plot(vals[s], y, mk, color=col, ms=4.6, mec=fs.DARK, mew=0.4, zorder=2)
            out.append(["b", lab, slab, "", vals[s], "", ""])
    ax.set_yticks(range(len(items)))
    ax.set_yticklabels([i[0] for i in items])
    ax.invert_yaxis()
    ax.set_xlim(0, 50)
    ax.set_xlabel("share of reviews (%)")
    ax.set_title("restaurant reviews: reported shares")
    ax.legend(handles=[plt.Line2D([0], [0], marker=mk, color=col, lw=0, ms=4.6, mec=fs.DARK, mew=0.4, label=lab) for _, lab, col, mk in srcs],
              loc="upper center", bbox_to_anchor=(0.1, -0.24), ncol=3, columnspacing=1.0, handletextpad=0.2)
    fs.panel(ax, "b", x=-0.86)

    # c: pull-request judge
    ax = fig.add_subplot(gs[1, 1])
    rows = [("privacy fix (yes / no):\nsame model", P[f"is_privacy_related | deposit vs {GA}"], fs.GREY),
            ("privacy fix (yes / no):\nnewer model", P[f"is_privacy_related | deposit vs {GB}"], fs.RED),
            ("confidence-5 fix:\nsame model", P[f"confidence-5 privacy fix | deposit vs {GA}"], fs.GREY),
            ("confidence-5 fix:\nnewer model", P[f"confidence-5 privacy fix | deposit vs {GB}"], fs.RED)]
    for y, (lab, d, col) in enumerate(rows):
        ax.plot(d["ci95"], [y, y], color=col, lw=2.4, solid_capstyle="butt", alpha=0.85)
        ax.plot(d["changed_pct"], y, "o", color=col, ms=5, mec=fs.DARK, mew=0.5)
        ax.text(d["ci95"][1] + 0.6, y, f"{d['changed_pct']:.1f}%", va="center", fontsize=7, color=fs.DARK)
        out.append(["c", lab.replace("\n", " "), "judgment differs from the deposit, % of pull requests", d["n"], d["changed_pct"], d["ci95"][0], d["ci95"][1]])
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels([r[0] for r in rows])
    ax.invert_yaxis()
    ax.set_xlim(0, 24)
    ax.set_xlabel("judgments that differ from the deposit (%)")
    ax.set_title(f"pull-request judge (n = {rows[0][1]['n']})")
    fs.panel(ax, "c", x=-0.6)

    savefig(fig, ROOT / "figures" / "instrument_use_cases.png")
    with open(ROOT / "data" / "instrument_use_figure.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["panel", "row", "quantity_or_source", "n", "value_pct", "ci95_lo", "ci95_hi"])
        w.writerows(out)
    print("-> figures/instrument_use_cases.png, data/instrument_use_figure.csv")


if __name__ == "__main__":
    main()

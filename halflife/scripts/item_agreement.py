# -*- coding: utf-8 -*-
"""Item-level agreement (no API calls): agreement between the pre-retirement baseline and each successor arm,
recomputed from the archived replies with the runner's own parsers.

For every prompt-level paper whose prediction is a discrete label (classification or multiple choice, parsed to a
short string), per arm:
  flip_pct        share of items whose parsed label differs between baseline seed 0 and the successor
  floor_pct       same quantity between baseline seed 0 and baseline seed 1 (the model against itself)
  max_share_shift largest change, in points, of any label's share among the items (a prevalence estimate)
  tvd             total variation distance between the two predicted-label distributions

python scripts/item_agreement.py   ->  data/instrument_use/item_agreement.csv (then item_agreement_summary.py and
instrument_use_tables.py for Supplementary Table 50). Reads the item archives of the prompt-level runs
(runs/tierb*/**/items.jsonl), which are in the Zenodo deposit and not in the repository: without them the committed CSV is left as it is.
"""
import csv, json, sys, io
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HALF = ROOT / "halflife"
sys.path.insert(0, str(HALF / "harness"))
import tierb_runner as R  # noqa: E402

OUT = ROOT / "halflife" / "data" / "instrument_use" / "item_agreement.csv"
ARMS = {"vendor": "designated replacement", "gpt41": "gpt-4.1", "open70b": "Llama 3.3 70B", "gemini_flash": "Gemini 3.8 Flash"}
P3 = {(r["wid"], r["arm"]): r for r in csv.DictReader(open(HALF / "data" / "p3_summary.csv", encoding="utf-8-sig"))}


def preds_for(wid, run_dir, cfg, hook, seed):
    """{item id: parsed prediction} for one archive and seed; None when ids repeat (pairing by hash not attempted here)."""
    items_p = run_dir / "items.jsonl"
    if not items_p.exists() or not (run_dir / "calls.jsonl").exists():
        return None
    items = [json.loads(l) for l in open(items_p, encoding="utf-8") if l.strip()]
    if len({it["id"] for it in items}) < len(items):
        return None
    res = R.load_results(run_dir)
    out = {}
    for it in items:
        r = res.get((it["id"], seed))
        if not r:
            continue
        try:
            text = r["response"]["choices"][0]["message"].get("content")
        except Exception:
            continue
        try:
            p = hook.parse(text, cfg) if hook and hasattr(hook, "parse") else R.parse_output(text, cfg["output"].get("parse"))
        except Exception:
            p = None
        out[it["id"]] = p
    return out


def discrete(preds):
    vals = [v for v in preds.values() if v is not None]
    if not vals or not all(isinstance(v, str) for v in vals):
        return False
    if max(len(v) for v in vals) > 40:
        return False
    return len(set(R.norm(v) for v in vals)) <= 12


def compare(a, b):
    ids = [i for i in a if i in b]
    if len(ids) < 30:
        return None
    na = [R.norm(a[i]) if a[i] is not None else "<unparsed>" for i in ids]
    nb = [R.norm(b[i]) if b[i] is not None else "<unparsed>" for i in ids]
    flips = sum(x != y for x, y in zip(na, nb))
    ca, cb = Counter(na), Counter(nb)
    labs = sorted(set(ca) | set(cb))                     # sorted: with two labels the shifts tie (+x and -x), and a set's order changes from run to run
    shifts = {l: 100 * (cb[l] - ca[l]) / len(ids) for l in labs}
    top = max(labs, key=lambda l: round(abs(shifts[l]), 9))   # the first label in alphabetical order among those tied
    return {"n": len(ids), "flip_pct": round(100 * flips / len(ids), 1), "tvd": round(sum(abs(v) for v in shifts.values()) / 2, 1),
            "max_share_shift": round(shifts[top], 1), "label": top, "unparsed_b": nb.count("<unparsed>")}


def main():
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
    rows, skipped = [], Counter()
    wids = sorted(p.stem for p in R.CONFIGS.glob("W*.json") if not p.stem.endswith("v2"))
    for wid in wids:
        base_dir = HALF / "runs" / "tierb" / wid
        if not (base_dir / "result.json").exists():
            continue
        try:
            cfg = R.load_cfg(wid)
        except Exception as e:
            skipped["config"] += 1
            continue
        if cfg.get("task", {}).get("type") not in ("classification", "mcq"):
            skipped["not classification or multiple choice"] += 1
            continue
        try:
            hook = R.load_hook(wid)
        except Exception:
            skipped["hook failed to load"] += 1
            continue
        b0 = preds_for(wid, base_dir, cfg, hook, 0)
        if b0 is None:
            skipped["repeated ids or no archive"] += 1
            continue
        if not discrete(b0):
            skipped["prediction not a short label"] += 1
            continue
        b1 = preds_for(wid, base_dir, cfg, hook, 1)
        floor = compare(b0, b1) if b1 else None
        for arm, name in ARMS.items():
            d = HALF / "runs" / "tierb_p3" / arm / wid
            a0 = preds_for(wid, d, cfg, hook, 0)
            if not a0:
                continue
            c = compare(b0, a0)
            if not c:
                continue
            p = P3.get((wid, arm), {})
            rows.append({"wid": wid, "task": cfg["task"]["type"], "arm": name, "n_items": c["n"], "flip_pct": c["flip_pct"],
                         "floor_pct": floor["flip_pct"] if floor else "", "tvd_pts": c["tvd"], "max_share_shift_pts": c["max_share_shift"],
                         "label_most_shifted": c["label"], "unparsed_successor": c["unparsed_b"],
                         "delta_vs_baseline_pts": p.get("delta_vs_baseline_pts", ""), "class_vs_baseline": p.get("class_vs_baseline", ""),
                         "title": (cfg.get("title") or "")[:80]})
    if not rows:
        print(f"no item archives under runs/tierb* (they are in the Zenodo deposit): {OUT.relative_to(ROOT)} left unchanged")
        return
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader(); w.writerows(rows)
    print(f"-> {OUT.relative_to(ROOT)}: {len(rows)} rows, {len({r['wid'] for r in rows})} papers; skipped {dict(skipped)}")


if __name__ == "__main__":
    main()

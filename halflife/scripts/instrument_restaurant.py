# -*- coding: utf-8 -*-
"""Instrument-use case study, adapter: Jordanian restaurant reviews (Zenodo 22061933; labels by claude-sonnet-4-6, Protocol v2.0).
The request is the deposited one: CODEBOOK and PROMPT_TEMPLATE are read from the deposited llm_classify_v2.py (parsed,
not executed), reviews go 30 per call in file order with the text cut at 600 characters, max_tokens 4000, one user
message, no sampling parameters. Arms: the original model (still served) and the current model of the same family.
Usage: python instrument_restaurant.py <model> [--batches N | --all] [--cap USD] [--tag _r2] [--dry]
"""
import ast, csv, json, random, re, sys, io
from pathlib import Path
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", line_buffering=True)
sys.path.insert(0, str(Path(__file__).resolve().parent))
import instrument_lib as s1lib
ROOT = s1lib.ROOT
DEP = ROOT / "halflife/external/instrument_deposits/22061933"
a = sys.argv[1:]
model = a[0]
nb = None if "--all" in a else int(a[a.index("--batches") + 1]) if "--batches" in a else 17
cap = float(a[a.index("--cap") + 1]) if "--cap" in a else 2.0
tag = a[a.index("--tag") + 1] if "--tag" in a else ""   # a second, independent pass on the same model (run-to-run floor)

src = ast.parse((DEP / "llm_classify_v2.py").read_text(encoding="utf-8"))
const = {t.id: ast.literal_eval(n.value) for n in src.body if isinstance(n, ast.Assign)
         for t in n.targets if isinstance(t, ast.Name) and t.id in ("CODEBOOK", "PROMPT_TEMPLATE", "BATCH_SIZE", "MODEL",
                                                                   "VALID_THEMES", "VALID_ASPECTS", "VALID_SENTIMENTS")}
rows = [r for r in csv.DictReader(open(DEP / "primary_8671_reviews.csv", encoding="utf-8-sig")) if (r["text"] or "").strip()]
B = const["BATCH_SIZE"]
batches = [rows[i:i + B] for i in range(0, len(rows), B)]
pick = list(range(len(batches))) if nb is None else sorted(random.Random(20261222).sample(range(len(batches)), nb))
groups = [(k, batches[k]) for k in pick]
opt = lambda name, default: int(a[a.index(name) + 1]) if name in a and a.index(name) + 1 < len(a) and a[a.index(name) + 1].isdigit() else default
if "--shuffle" in a:      # same reviews, regrouped at random: does the company a review keeps in a call change its label?
    pool = [r for _, b in groups for r in b]
    random.Random(opt("--shuffle", 7)).shuffle(pool)
    groups = [(1000 + j, pool[i:i + B]) for j, i in enumerate(range(0, len(pool), B))]
if "--reorder" in a:      # same calls, same company, order inside each call shuffled: position alone
    rng = random.Random(opt("--reorder", 5))
    groups = [(k, rng.sample(b, len(b))) for k, b in groups]
if "--single" in a:       # one review per call: no company at all
    pool = [r for _, b in groups for r in b]
    pool = random.Random(3).sample(pool, opt("--single", 120))
    groups = [(2000 + j, [r]) for j, r in enumerate(pool)]
reqs = []
for k, b in groups:
    block = "\n".join(f"{i + 1}. {str(r['text'])[:600]}" for i, r in enumerate(b))
    prompt = const["PROMPT_TEMPLATE"].format(codebook=const["CODEBOOK"], n=len(b), reviews_block=block)
    reqs.append({"id": f"b{k:03d}", "model": model, "meta": {"batch": k, "review_ids": [r["review_id"] for r in b]},
                 "body": {"model": model, "max_tokens": 4000, "messages": [{"role": "user", "content": prompt}]}})
print(model, "batches", len(reqs), "reviews", sum(len(r["meta"]["review_ids"]) for r in reqs), "prompt chars", len(reqs[0]["body"]["messages"][0]["content"]))
if "--dry" in a:
    sys.exit()
run_dir = ROOT / "halflife/runs/instrument_use" / f"22061933_{model}{tag}"
res = s1lib.run(reqs, run_dir, cap, workers=8 if "--single" in a else 4, label=model)

out, bad = [], 0
for q in reqs:
    r = res.get(q["id"])
    if not r:
        bad += 1; continue
    text = s1lib.text_of(model, r["response"]).strip()
    m = re.search(r"\[.*\]", text, re.DOTALL)
    try:
        parsed = json.loads(m.group(0))
        assert len(parsed) == len(q["meta"]["review_ids"])
    except Exception:
        bad += 1; print("unparsed", q["id"], r["response"].get("stop_reason"), text[:80].replace("\n", " ")); continue
    for rid, p in zip(q["meta"]["review_ids"], parsed):
        ok = p.get("theme") in const["VALID_THEMES"] and p.get("aspect") in const["VALID_ASPECTS"] and p.get("sentiment") in const["VALID_SENTIMENTS"]
        out.append({"review_id": rid, "batch": q["meta"]["batch"], "theme": p.get("theme"), "aspect": p.get("aspect"),
                    "sentiment": p.get("sentiment"), "schema_ok": int(ok)})
with open(run_dir / "labels.csv", "w", encoding="utf-8", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
print("labels", len(out), "unparsed batches", bad, "schema violations", sum(1 - o["schema_ok"] for o in out))

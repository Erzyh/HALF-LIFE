# -*- coding: utf-8 -*-
"""Instrument-use case study, adapter: PrivacyPR judge (Zenodo 23744764; labels by gemini-2.5-flash-lite).
Prompt: the deposited judge_system.txt and judge_task.txt, joined as in the deposited llm_judge.py (_call_gemini sends
"<system prompt>\n\n<user message>" as one text with no generation settings); the pull-request block is built by the
deposited _format_pr_data (taken from the source with ast, only that function and its constant are compiled).
Inputs: the deposited record plus the diffs restored from GitHub; only records whose every deposited patch digest was
matched are used. The deposit removed author names and e-mail addresses, so those fields are empty in both arms.
Usage: python instrument_privacypr.py <model> [--cap USD] [--dry]
"""
import ast, csv, io, json, re, sys, zipfile
from pathlib import Path
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", line_buffering=True)
sys.path.insert(0, str(Path(__file__).resolve().parent))
import instrument_lib as s1lib
ROOT = s1lib.ROOT
a = sys.argv[1:]; model = a[0]
cap = float(a[a.index("--cap") + 1]) if "--cap" in a else 2.0
zc = zipfile.ZipFile(ROOT / "halflife/external/instrument_deposits/23744764/privacypr_code.zip")
system = zc.read("code/configs/prompts/judge_system.txt").decode("utf-8")
task = zc.read("code/configs/prompts/judge_task.txt").decode("utf-8")
tree = ast.parse(zc.read("code/src/gdpr_violation/llm_judge.py").decode("utf-8"))
keep = [n for n in tree.body if (isinstance(n, ast.FunctionDef) and n.name == "_format_pr_data")
        or (isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "_MAX_PATCH_CHARS")]
ns = {}
exec(compile(ast.Module(body=keep, type_ignores=[]), "llm_judge_excerpt", "exec"), ns)   # a pure string formatter
fmt = ns["_format_pr_data"]
patches = {}
for l in open(ROOT / "halflife/external/instrument_deposits/23744764_rehydrated/patches.jsonl", encoding="utf-8"):
    r = json.loads(l)
    if not r["error"] and r["verified"] == r["expected"]:
        patches[r["url"]] = r["patches"]
reqs, gold = [], {}
with zipfile.ZipFile(ROOT / "halflife/external/instrument_deposits/23744764/privacypr_data.zip").open("data/prs.jsonl") as fh:
    for line in fh:
        r = json.loads(line)
        if r["url"] not in patches:
            continue
        for d in r.get("diff_files") or []:
            d["patch"] = patches[r["url"]].get(d.get("filename"))
        user = task.replace("{pr_data}", fmt(r)).replace("{url}", r.get("url") or "")
        rid = re.sub(r"[^A-Za-z0-9]+", "_", r["url"].split("github.com/")[1])
        gold[rid] = r["judgment"]
        reqs.append({"id": rid, "model": model, "meta": {"url": r["url"]},
                     "body": {"model": model, "messages": [{"role": "user", "content": f"{system}\n\n{user}"}]}})
chars = sorted(len(q["body"]["messages"][0]["content"]) for q in reqs)
print(model, "requests", len(reqs), "prompt chars median", chars[len(chars) // 2], "max", chars[-1], "total", sum(chars))
if "--dry" in a:
    sys.exit()
run_dir = ROOT / "halflife/runs/instrument_use" / f"23744764_{model}"
res = s1lib.run(reqs, run_dir, cap, workers=6, label=model)


def parse(text):
    t = re.sub(r"^\s*```[a-zA-Z0-9_-]*\s*\n?|\n?\s*```\s*$", "", text.strip())
    i, j = t.find("{"), t.rfind("}")
    try:
        return json.loads(t[i:j + 1])
    except Exception:
        return None


out = []
for q in reqs:
    r = res.get(q["id"]); g = gold[q["id"]]
    p = parse(s1lib.text_of(model, r["response"])) if r else None
    out.append({"id": q["id"], "url": q["meta"]["url"], "dep_privacy": g.get("is_privacy_related"), "dep_where": g.get("where_is_the_fix"),
                "dep_conf": g.get("confidence_level"), "dep_fix_type": "|".join(sorted(g.get("fix_type") or [])),
                "new_privacy": None if not isinstance(p, dict) else p.get("is_privacy_related"),
                "new_where": None if not isinstance(p, dict) else p.get("where_is_the_fix"),
                "new_conf": None if not isinstance(p, dict) else p.get("confidence_level"),
                "new_fix_type": "" if not isinstance(p, dict) else "|".join(sorted(x for x in (p.get("fix_type") or []) if isinstance(x, str))),
                "parsed": int(isinstance(p, dict))})
with open(run_dir / "labels.csv", "w", encoding="utf-8", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
ok = [o for o in out if o["parsed"] and o["new_privacy"] in (True, False)]
print("parsed", len(ok), "of", len(out), "| agreement on is_privacy_related with the deposit:",
      round(sum(o["new_privacy"] == o["dep_privacy"] for o in ok) / max(1, len(ok)), 4),
      "| share true: deposit", round(sum(o["dep_privacy"] for o in ok) / max(1, len(ok)), 4), "new", round(sum(o["new_privacy"] for o in ok) / max(1, len(ok)), 4))

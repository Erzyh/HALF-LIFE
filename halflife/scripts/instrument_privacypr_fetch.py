# -*- coding: utf-8 -*-
"""Instrument-use case study, PrivacyPR (Zenodo 23744764): restore the diff text of a seeded sample of pull requests from the GitHub REST
API (the deposit keeps only a SHA-256 digest per file patch) and check each patch against the deposited digest.
Same endpoint as the deposit's own rehydrate.py (/repos/{owner}/{repo}/pulls/{n}/files). Calls go through the gh CLI.
Output: halflife/external/instrument_deposits/23744764_rehydrated/patches.jsonl (third-party text, not committed).
"""
import hashlib, io, json, random, subprocess, sys, zipfile
from pathlib import Path
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", line_buffering=True)
ROOT = Path(__file__).resolve().parents[2]
N = int(sys.argv[1]) if len(sys.argv) > 1 else 300
recs = []
with zipfile.ZipFile(ROOT / "halflife/external/instrument_deposits/23744764/privacypr_data.zip").open("data/prs.jsonl") as fh:
    for line in fh:
        r = json.loads(line)
        if isinstance(r.get("judgment"), dict) and r["judgment"].get("is_privacy_related") in (True, False):
            recs.append(r)
pick = random.Random(20261222).sample(recs, N)
out_dir = ROOT / "halflife/external/instrument_deposits/23744764_rehydrated"; out_dir.mkdir(exist_ok=True)
outp = out_dir / "patches.jsonl"
done = {json.loads(l)["url"] for l in open(outp, encoding="utf-8")} if outp.exists() else set()
dec = json.JSONDecoder()
with open(outp, "a", encoding="utf-8") as fh:
    for k, r in enumerate(pick):
        if r["url"] in done:
            continue
        p = subprocess.run(["gh", "api", f"repos/{r['repository']}/pulls/{r['number']}/files?per_page=100", "--paginate"],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        files, err = [], None
        if p.returncode != 0:
            err = (p.stderr or "")[:200]
        else:
            s, i = p.stdout, 0
            while i < len(s):
                while i < len(s) and s[i].isspace():
                    i += 1
                if i >= len(s):
                    break
                obj, i = dec.raw_decode(s, i)
                files.extend(obj)
        got = {f.get("filename"): f.get("patch") for f in files}
        exp = [d for d in r.get("diff_files") or [] if d.get("patch_sha256")]
        ok = sum(1 for d in exp if got.get(d["filename"]) is not None
                 and hashlib.sha256(got[d["filename"]].encode("utf-8")).hexdigest() == d["patch_sha256"])
        fh.write(json.dumps({"url": r["url"], "error": err, "expected": len(exp), "verified": ok, "patches": got}, ensure_ascii=False) + "\n")
        fh.flush()
        if k % 25 == 0:
            print(k, r["url"], "expected", len(exp), "verified", ok, err or "")
print("done")

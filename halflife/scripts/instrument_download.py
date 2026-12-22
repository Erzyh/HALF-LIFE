# -*- coding: utf-8 -*-
"""Instrument-use case studies: download the files of the deposits judged re-codable (data/instrument_use/screening/verdicts.csv,
verdict A) from Zenodo. Third-party data: kept under halflife/external/instrument_deposits/<id>/ (git-ignored), never committed or
redistributed, and read only with `python -I` (isolated mode), because a downloaded archive is untrusted input.
The id in the DOI can be the concept id; the record JSON gives the file links of the version it resolves to.
Usage: python instrument_download.py <id> [<id> ...] [--only substring] [--skip substring]
"""
import json, sys, io, time, urllib.request
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", line_buffering=True)
UA = {"User-Agent": "halflife-stage1 (academic research)"}
args = sys.argv[1:]
only = [args[i + 1] for i, a in enumerate(args) if a == "--only"]
skip = [args[i + 1] for i, a in enumerate(args) if a == "--skip"] + ["Models.zip"]
ids = [a for i, a in enumerate(args) if a.isdigit()]


def get(url, timeout=120):
    for k in range(5):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout)
        except Exception as e:
            wait = 15 + 30 * k
            ra = getattr(e, "headers", None) and e.headers.get("retry-after")
            if ra and ra.isdigit():
                wait = int(ra) + 2
            print("  retry", url[-70:], repr(e)[:60], wait)
            time.sleep(wait)
    raise RuntimeError(url)


manifest = []
for rid in ids:
    rec = json.loads(get(f"https://zenodo.org/api/records/{rid}").read())
    dest = ROOT / "halflife/external/instrument_deposits" / rid
    dest.mkdir(parents=True, exist_ok=True)
    for f in rec["files"]:
        key, size = f["key"], f["size"]
        if any(s in key for s in skip) or (only and not any(s in key for s in only)):
            print("skip", rid, key, f"{size / 1e6:.1f} MB")
            continue
        out = dest / key.replace("/", "_")
        if not (out.exists() and out.stat().st_size == size):
            t = time.time()
            with get(f["links"]["self"], timeout=900) as resp, open(out, "wb") as fh:
                while True:
                    b = resp.read(1 << 20)
                    if not b:
                        break
                    fh.write(b)
            time.sleep(1)
        ok = out.stat().st_size == size
        print("ok  " if ok else "BAD ", rid, key, f"{out.stat().st_size / 1e6:.1f} MB")
        manifest.append({"id": rid, "version_record": rec["id"], "doi": rec.get("doi"), "file": key, "bytes": size,
                         "checksum": f.get("checksum"), "license": (rec.get("metadata", {}).get("license") or {}).get("id"), "ok": ok})
mp = ROOT / "halflife/data/instrument_use/download_manifest.json"
mp.parent.mkdir(exist_ok=True)
old = json.load(open(mp, encoding="utf-8")) if mp.exists() else []
keep = [m for m in old if (m["id"], m["file"]) not in {(x["id"], x["file"]) for x in manifest}]
json.dump(keep + manifest, open(mp, "w", encoding="utf-8"), indent=1)
print("done", len(manifest), "files")

# -*- coding: utf-8 -*-
"""Screening of instrument-use deposits, step 2: file lists of the hand-picked candidates, from the repositories' public APIs
(Zenodo, figshare, 4TU; DataCite record otherwise). Metadata only: file names and sizes, no file is downloaded.

The pick (row numbers of the two listings printed from datacite_candidates.csv on 2026-12-22: rows with a tool
sentence, without / with evaluation wording) is the first author's reading of title and model sentences: deposits where a commercial
model coded, classified or scored material for a study of something else. Literature-extraction databases are left out
(their source PDFs are not deposited).
-> data/instrument_use/screening/file_lists.json
"""
import csv, json, re, sys, io, time, html, urllib.parse, urllib.request
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "halflife" / "data" / "instrument_use" / "screening"
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
UA = {"User-Agent": "halflife-stage0 (academic research; metadata only)"}
CORE = [1, 3, 7, 16, 20, 28, 33, 40, 42, 43, 48, 49, 56, 57, 60, 62, 63, 67, 69, 72, 73, 77, 95, 97, 104, 114, 118, 120, 127, 129, 137, 139, 143, 144, 152, 165, 167, 168, 169]
EVAL = [3, 15, 17, 19, 20, 25, 36, 39, 42, 43, 48]


def get(url):
    for k in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception as e:
            err = e; time.sleep(2 + 3 * k)
    return {"_error": repr(err)[:150]}


def clean(s):
    s = html.unescape(html.unescape(s or "")); s = re.sub(r"<[^>]+>", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def details(doi):
    d = {"files": None, "source": None}
    m = re.match(r"10\.5281/zenodo\.(\d+)", doi)
    if m:
        z = get("https://zenodo.org/api/records/" + m.group(1))
        if "_error" not in z:
            md = z.get("metadata") or {}
            d.update(source="zenodo api", files=[(f.get("key"), f.get("size")) for f in (z.get("files") or [])], license=(md.get("license") or {}).get("id"),
                     access=md.get("access_right"), description=clean(md.get("description"))[:6000], pubdate=md.get("publication_date"),
                     related=[(r.get("relation"), r.get("identifier")) for r in (md.get("related_identifiers") or [])][:10],
                     creators=[c.get("name") for c in (md.get("creators") or [])][:6], record_doi=z.get("doi"))
            return d
        d["api_error"] = z["_error"]
    m = re.match(r"10\.(?:6084/m9\.figshare|4121/[\w-]+|25394/\w+)\.?(\d+)?", doi)
    if doi.startswith("10.6084/m9.figshare."):
        fid = doi.split("figshare.")[1].split(".")[0]
        z = get("https://api.figshare.com/v2/articles/" + fid)
        if "_error" not in z:
            d.update(source="figshare api", files=[(f.get("name"), f.get("size")) for f in (z.get("files") or [])], license=(z.get("license") or {}).get("name"),
                     description=clean(z.get("description"))[:6000], pubdate=z.get("published_date"), related=[(r.get("relation"), r.get("identifier")) for r in (z.get("related_materials") or [])][:10],
                     creators=[a.get("full_name") for a in (z.get("authors") or [])][:6])
            return d
        d["api_error"] = z["_error"]
    z = get("https://api.datacite.org/dois/" + urllib.parse.quote(doi, safe="/"))
    a = (z.get("data") or {}).get("attributes") or {}
    d.update(source="datacite record", formats=a.get("formats"), sizes=a.get("sizes"), description=clean(" ".join((x.get("description") or "") for x in (a.get("descriptions") or [])))[:6000],
             related=[(r.get("relationType"), r.get("relatedIdentifier")) for r in (a.get("relatedIdentifiers") or [])][:10], url=a.get("url"),
             creators=[c.get("name") for c in (a.get("creators") or [])][:6], rights=[r.get("rightsIdentifier") or r.get("rights") for r in (a.get("rightsList") or [])][:2])
    return d


def main():
    rows = list(csv.DictReader(open(OUT / "datacite_candidates.csv", encoding="utf-8-sig")))
    core = [x for x in rows if x["tool_sentence"] == "1" and x["eval_words"] == "0"]
    ev = [x for x in rows if x["tool_sentence"] == "1" and x["eval_words"] == "1"]
    pick = [core[i - 1] for i in CORE] + [ev[i - 1] for i in EVAL]
    out = []
    for x in pick:
        d = details(x["doi"]); d.update(doi=x["doi"], title=x["title"], publisher=x["publisher"], year=x["year"], type=x["type"])
        out.append(d)
        f = d.get("files")
        print(x["doi"], "|", d["source"], "|", (f"{len(f)} files, {sum((s or 0) for _, s in f) / 1e6:.1f} MB" if f is not None else f"formats {len(d.get('formats') or [])}"), "|", x["title"][:60], flush=True)
        time.sleep(0.7)
    (OUT / "file_lists.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()

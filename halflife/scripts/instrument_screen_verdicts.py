# -*- coding: utf-8 -*-
"""Screening of instrument-use deposits, step 3: verdict on the 50 candidates after reading their file lists (file_lists.json).
Row numbers are positions in that JSON (1-based). Read on 2026-12-22: title, description, file names and sizes, licence.
File contents were NOT opened (nothing was downloaded).
  A  texts (or rebuildable inputs) and the commercial model's labels are both in the deposit, licence allows reuse,
     and the deposit or its paper reports a quantity computed from the labels (shares, trends, counts)
  B  re-codable, but a small pilot, a method comparison, or a multi-model label set without a headline quantity
  C  cannot tell from the file list (archive only, repository without a public file API, texts possibly absent)
  X  not usable (images/video needed, restricted or empty record, tweet IDs only, code only, model used marginally)
-> data/instrument_use/screening/verdicts.csv
"""
import csv, json, sys, io
from collections import Counter
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
V = {
 20: ("A", "GPT-4o", "61,941 Reddit posts with phenotype labels in one CSV (19.9 MB) and the paper PDF"),
 22: ("A", "Claude Sonnet 4.6 (GPT-5 as second annotator)", "8,671 reviews with annotations, gold standard of 300, figures of aspect satisfaction and complaint taxonomy"),
 24: ("A", "Gemini 2.5 Flash-Lite", "4,131 pull requests annotated for privacy fix and fix type; data, results and code archives (12.8 MB)"),
 47: ("A", "Gemini 2.5 Flash", "commit classification by change taxonomy for an empirical study of model repositories; one 608 MB archive"),
 42: ("A", "GPT-4o", "YouTube comment corpus with GPT-4o sentiment, human-annotated subset and codebook (1.3 MB)"),
 44: ("A", "Gemini 2.5 Flash Lite, GPT-5 Nano, Grok 4.1 Fast (ensemble with a fine-tuned ModernBERT)", "5.6 million Congressional speeches and tweets with labels, and the paper PDF; 729 MB archive"),
 50: ("A", "GPT-4o", "toxicity ratings of 2,418 FDA-approved drugs from public drug labels; CSV 42 MB"),
 29: ("A", "GPT-3.5", "fact-check corpus with GPT-3.5 annotations beside the raw corpus (14 + 11 MB)"),
 15: ("A", "Gemini 2.5 Pro (GPT-4o for blind re-scoring of 100)", "AI-exposure scores of 502 occupations in Spain, JSON and method PDF; inputs are occupation descriptions"),
 49: ("A", "Gemini 2.0 Flash", "classification of open models into software-engineering activities; 11.5 MB package"),
 21: ("A", "GPT-5-mini", "topics of 25 years of conference papers from title and abstract; article-level table (1.2 MB)"),
 9:  ("B", "GPT-4", "concordances of ethnonyms in 40 Norwegian works with GPT-4 codes and a chi-square analysis; small"),
 16: ("B", "Gemini 2.5 Pro", "pilot: inputs, prompts and outputs in one workbook"),
 19: ("B", "Gemini 2.5 Pro (topic labels), ChatGPT vision (transcription)", "diary-style entries with topic labels; data set only"),
 32: ("B", "GPT-5", "8,601 Italian tweets with human, RoBERTa and two GPT-5 annotation layers; method comparison"),
 41: ("B", "Claude 4.5 Sonnet, Gemini 3 Flash, ChatGPT 5, DeepSeek V3.2", "Uyghur texts with per-model topic and sentiment labels; data set only"),
 35: ("B", "ChatGPT", "survey free-text coded with ChatGPT, logs deposited; small"),
 36: ("B", "GPT-4o, Mistral Large 2, Gemini 2.0 Flash", "emotion annotation of app reviews; conclusion is about the annotation method"),
 45: ("B", "not named in the listing", "privacy-policy annotation validated against human codes; 2.1 GB archive"),
 43: ("C", "ChatGPT Batch API (party name resolution)", "34.9 MB archive; the model step is entity resolution, role in the main result unclear"),
 14: ("C", "GPT-4o", "0.2 MB package: labels and prompts, tweets probably absent"),
 18: ("C", "GPT-4.1, GPT-3.5-turbo, Claude Sonnet 4.6, Gemini 2.5 Pro", "code archive; Twitter texts probably absent"),
 17: ("C", "as 18 (same project)", "code archive"),
 13: ("C", "GPT-4o mini (multimodal)", "TikTok metadata and comments present, videos needed for the classification"),
 25: ("C", "GPT-5.6", "0.8 MB archive cannot hold 86,544 comments; and the model is current, so no successor yet"),
 33: ("C", "GPT-5 with Perplexity Pro and human verification", "labelled Reddit sample (1.1 MB) beside large raw files"),
 10: ("C", "GPT-4o, Mistral Large, Claude Haiku", "no file list (record resolved through DataCite only)"),
 1:  ("C", "not named in the listing", "4TU record, file list not read"),
 2:  ("C", "OpenAI API", "DataverseNL record, file list not read"),
 3:  ("C", "ChatGPT 4.0 mini", "Dryad record, file list not read"),
 4:  ("C", "GPT-4 beside two human coders", "ICPSR record, file list not read"),
 6:  ("C", "GPT-5 mini", "Mendeley Data record, file list not read"),
 7:  ("C", "Gemini 2.5 Pro", "Purdue record, file list not read"),
 40: ("C", "GPT-5 mini as judge", "DaRUS record, 109 files, not read"),
 28: ("X", "Claude and ChatGPT", "exploratory comparison in a small policy-document table"),
 26: ("X", "ChatGPT", "94 approaches classified with assistance; too small and assisted, not automated"),
 27: ("X", "GPT-4o", "model used only to supplement registry-based assignment"),
 46: ("X", "GPT-4o mini", "image-hashtag labels; original images not deposited"),
 38: ("X", "GPT-4o", "coding of cartoons; images needed"),
 37: ("X", "ChatGPT", "model only corroborates human coding"),
 39: ("X", "ChatGPT", "record holds an unrelated PDF"),
 8:  ("X", "GPT-3.5 Turbo", "model writes cluster names; no label to compare"),
 11: ("X", "GPT-4o", "record lists no public files"),
 30: ("X", "GPT-4", "record lists no public files"),
 34: ("X", "ChatGPT 5.1", "record lists no public files"),
 31: ("X", "GPT-3.5-Turbo", "tweet IDs only"),
 12: ("X", "OpenAI API", "one script, no data"),
 23: ("X", "ChatGPT agent", "data set compiled by an agent, not a coding task"),
 5:  ("X", "Gemini, ChatGPT", "IEEE DataPort, login required"),
 48: ("X", "GPT-4o", "extraction from PDF pages that are not deposited"),
}
d = json.load(open(ROOT / "halflife/data/instrument_use/screening/file_lists.json", encoding="utf-8"))
assert len(V) == len(d) == 50
rows = []
for i, x in enumerate(d, 1):
    v, model, basis = V[i]
    f = x.get("files") or []
    rows.append({"verdict": v, "doi": x["doi"], "repository": x["publisher"], "year": x["year"], "title": x["title"][:160], "model_as_stated": model,
                 "n_files": len(f) if x.get("files") is not None else "", "total_mb": round(sum((s or 0) for _, s in f) / 1e6, 1) if f else "",
                 "licence": x.get("license") or "; ".join(str(r) for r in (x.get("rights") or []) if r)[:40], "basis": basis, "file_contents_read": "no"})
rows.sort(key=lambda r: "ABCX".index(r["verdict"]))
with open(ROOT / "halflife/data/instrument_use/screening/verdicts.csv", "w", newline="", encoding="utf-8-sig") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
print(Counter(r["verdict"] for r in rows))
for r in rows:
    if r["verdict"] == "A":
        print(f"  {r['doi']:28} {str(r['total_mb']):>7} MB  {r['model_as_stated'][:38]:38} {r['title'][:60]}")

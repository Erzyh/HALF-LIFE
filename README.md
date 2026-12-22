<h1 align="center">HALF-LIFE</h1>

<p align="center"><b>Executable half-life and successor stability of research using commercial language models</b></p>

<p align="center">
  <!-- swap for Zenodo's own badge (https://zenodo.org/badge/DOI/10.5281/zenodo.22995877.svg) once the record is published; it returns 403 while the record is restricted -->
  <a href="https://doi.org/10.5281/zenodo.22995877"><img src="https://img.shields.io/badge/DOI-10.5281%2Fzenodo.22995877-1682D4.svg" alt="DOI"></a>
  <a href="https://github.com/Erzyh/HALF-LIFE/actions/workflows/reproduce.yml"><img src="https://github.com/Erzyh/HALF-LIFE/actions/workflows/reproduce.yml/badge.svg" alt="Reproduce tables"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/code-MIT-blue.svg" alt="Code: MIT"></a>
  <a href="LICENSE-data"><img src="https://img.shields.io/badge/data-CC%20BY%204.0-lightgrey.svg" alt="Data: CC BY 4.0"></a>
  <a href="requirements.txt"><img src="https://img.shields.io/badge/python-3.13-3776AB.svg" alt="Python 3.13"></a>
  <a href="CITATION.cff"><img src="https://img.shields.io/badge/cite-CITATION.cff-green.svg" alt="Cite"></a>
</p>
<!-- at publication, add a paper badge (journal, DOI) as the first item of the row above -->

This repository holds the census, the re-execution harness and configurations, the analysis scripts and the data
tables behind the paper. It was built from the working repository at commit `5c7bd17` (2026-12-23); the
request-response archives of the re-executions and of the instrument-use case studies (3,329 files, 3.2 GB uncompressed)
are in the Zenodo record, not here.

## Summary

Tens of thousands of studies rely on commercial large language models that the vendors retire on their own schedules,
and shared code and data cannot restore a result once the model that produced it is gone. We measure how long such
results stay executable (the executable half-life: the median time from publication to the first loss of a named model)
and what becomes of them afterwards. Across 118,154 papers that name one of 169 OpenAI, Anthropic and Google
identifiers, 8% named a model that was already retired at publication and 17% of the rest had lost one by October 2026;
the half-life is 16.3 to 31.6 months. Among the 58,620 papers that name an identifier with a published retirement date
it is 9.4 months. Before the retirements of autumn 2026 we re-executed 107 papers on their original, still-callable
models: no repository-based re-execution died (0 of 25) and 54 of 86 prompt-level re-executions reproduced the reported
number. Moving the same configurations to four successors (the replacement designated by the vendor, a non-reasoning
successor, an open-weight model and another vendor's model) shifted 48 to 67% of the scorable results by more than five
points. Two case studies of deposited data sets that had been labelled with a commercial model show that the grouping
of items into calls and a newer model can each change deposited labels and summary shares, though not in every task.
From thirteen observed modes of loss we derive an eight-item preservation protocol and apply it to this study.

![Share of papers whose named model is still callable, by vendor, field and publication year (Fig. 2 of the paper)](halflife/figures/census_survival.png)

## What is where

| Path | Content |
|---|---|
| `halflife/target_models.json` | The 117 identifiers with a published retirement date (55 fixed on 2 September 2026, 20 added on 2 October, 6 on 11 October and 36 on 12 October under the completeness rule recorded in the file) with release and retirement dates and the vendor pages they were read from (`halflife/data/vendor_pages/`). |
| `halflife/data/` | Census (`census_v2.csv`), survival and sensitivity tables, Cox models, re-execution summaries, successor-condition summaries, loss typology, effort accounting, coding results, deposit manifest. Every table in the paper and the supplement is a file here. |
| `halflife/scripts/` | Harvest, aggregation, survival analysis, summaries, figures and supplementary tables. Scripts that need an API key are listed below; all others run from the committed data. |
| `halflife/harness/` | The re-execution harness: `tierb_runner.py` (prompt-level papers), `run_queue.py` (spending-capped queue), `openai_client.py` (OpenAI-compatible client for the four providers), per-paper configurations (`tierb/configs/`), hooks (`tierb/hooks/`), triage records (`tierb/W*.json`), claim cards for repository-based papers (`cards/`) and adapters (`adapters/`). |
| `halflife/runs/` | Per-run summaries: `result.json`, `prepare.json`, `budget.json`, `run_meta.json` for the pre-retirement runs (`runs/W*` repository-based, `runs/tierb/W*` prompt-level) the successor conditions and the robustness checks (`runs/tierb_p3/<condition>/W*`: `vendor`, `gpt41`, `open70b`, `gemini_flash`, `drift_ctrl`, `<condition>_rep`, `open70b_bf16`, `para_p1`, `para_p2`) and the repository-based papers re-run on the designated replacement (`runs/W*/successor_vendor/`). The full request and response logs are in the Zenodo deposit. |
| `halflife/figures/` | The figures of the paper and the supplement, as produced by the scripts. |
| `halflife/coding/` | Codebook for the manual coding of the census sample, the workbooks distributed to the coders (anonymised A to D), the returned pilot and main-sample sheets with the third-coder adjudication and the merge outputs, and the three-judge judgement of the re-execution results (blinded sheets, returns, condition key and the record of query rounds). |
| `halflife/data/instrument_use/`, `halflife/runs/instrument_use/` | The instrument-use case studies and the item-level agreement analysis: the DataCite screen of deposits (`screening/`), the inspection of eleven Zenodo deposits, the change rates of the two re-coded deposits (restaurant reviews, Zenodo 22061933; pull-request judge, Zenodo 23744764), the per-paper item agreement of the successor conditions, and the labels of every run (`labels.csv`: identifiers and labels only). The texts are not redistributed; `scripts/instrument_download.py` fetches the deposits from Zenodo into `halflife/external/`, which is git-ignored. |
| `halflife/SUPPLEMENTARY_TABLES.md` | Supplementary Tables 1 to 52, regenerated by `scripts/supp_tables.py`. |
| `halflife/ANALYSIS_PLAN.md`, `halflife/ANALYSIS_DEVIATIONS.md`, `halflife/SUPPLEMENTARY.md`, `halflife/coding/CODEBOOK.md` | The analysis plan fixed before the runs, the log of deviations from it, the supplementary notes and the codebook. These working documents are in Korean and are kept as written. |
| `MANIFEST.csv` | Path, size and SHA-256 of every file in this release. |

## Reproducing the tables and figures

Everything below runs from the committed data without an API key.

```bash
python -m venv .venv && . .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cd halflife
python scripts/census_survival.py      # Fig. 2, Supplementary Table 1, data/census_survival_summary.csv
python scripts/sensitivity.py          # Supplementary Tables 5-6, Supplementary Fig. S5a,b
python scripts/cox_model.py            # Table S7, Supplementary Fig. S6a
python scripts/cox_checks.py           # Tables S21-S23, Supplementary Fig. S6b
python scripts/lifecycle_figure.py     # Fig. 1b, data/model_lifecycles.csv
python scripts/reexec_forest.py        # Supplementary Fig. S2, data/reexec_forest.csv
python scripts/reexec_forest_by_category.py # Fig. 3
python scripts/drift_figure.py         # Supplementary Fig. S4
python scripts/p3_summary.py           # successor conditions, data/p3_summary.csv
python scripts/p3_figure.py            # Supplementary Fig. S3
python scripts/p3_figure_by_category.py # Fig. 4
python scripts/p3_repeat_summary.py    # Tables S27-S28 (seed-variance repeat)
python scripts/p3_bf16_summary.py      # Table S29 (BF16 check)
python scripts/p3_paraphrase_summary.py # Tables S30-S31 (wording check on the pinned models)
python scripts/tiera_successor_summary.py # Table S32 (repository-based papers on the designated replacement)
python scripts/format_cases_summary.py    # Table S33 (format-adaptation case studies)
python scripts/p3_selection_bounds.py     # Tables S34-S35 (joint re-weighting and bounds)
python scripts/census_extension.py        # Table S36, Supplementary Fig. S5c (still-served identifiers censored)
python scripts/claim_level_cases.py       # Table S37 (claim-level reading of the largest successor moves)
python scripts/temperature_summary.py     # Table S38 (temperature sensitivity check)
python scripts/robustness_notes.py     # Tables S24-S26
python scripts/loss_typology.py        # Tables S15-S16 (modes of loss, effort)
python scripts/results_report.py       # runs/RESULTS.md, the analysis-set ledger
python scripts/protocol_figure.py      # Fig. 6, data/protocol_map.csv
python scripts/judgment_merge.py       # three-judge judgement of survival: merged returns of the blinded sheets
python scripts/judgment_apply.py       # Tables S44-S45, data/judgment_final.csv (the judged classes used by the summaries above)
python scripts/coding_main_report.py   # Table S8 (manual coding of the 500-paper census sample, post-stratified)
python scripts/km_median_ci.py         # Table S42: cluster-bootstrap intervals of the median time to loss
python scripts/coding_executed_halflife.py # Table S47: time to loss on the identifiers the coders marked as executed
python scripts/rule_across_designs.py  # Table S48: one classification rule applied to both re-execution designs
python scripts/threshold_sensitivity.py # Table S49: sensitivity of the successor shares to the threshold and the scale
python scripts/item_agreement_summary.py # item-level agreement by successor condition (from data/instrument_use/item_agreement.csv)
python scripts/instrument_use_tables.py # Tables S50-S52 (item-level agreement, deposit inspection, instrument-use change rates)
python scripts/instrument_use_figure.py # Fig. 5 (instrument-use case studies)
python scripts/instrument_restaurant_grouping.py # grouping controls of the restaurant case, from runs/instrument_use/*/labels.csv
python scripts/instrument_privacypr_analyze.py   # pull-request case, from runs/instrument_use/*/labels.csv
python scripts/supp_tables.py          # SUPPLEMENTARY_TABLES.md
python scripts/check_regeneration.py   # runs the table scripts above and compares every table with the committed copy
```

The GitHub Actions workflow in `.github/workflows/reproduce.yml` runs `check_regeneration.py` on every push and fails
if a regenerated table differs from the committed one; the badge above reports its state. Six outputs are outside
that check because their inputs are not in this repository: `scripts/loss_typology.py` counts the call archives of the
Zenodo deposit for two rows of Supplementary Table 15, `scripts/format_cases_summary.py` (Table S33) re-scores the archived replies of
the deposit and leaves the committed table in place when the archives are absent, `scripts/item_agreement.py` (the per-paper file behind Table S50) re-parses the archived replies and likewise leaves the committed file in place, `scripts/instrument_restaurant_analyze.py` compares the runs with the labels of the source deposit, which has to be downloaded first, `scripts/drift_figure.py` (Supplementary Fig. S4)
reads a data file of a re-executed paper's own repository, and `scripts/trend_counts.py` (Fig. 1a) queries live OpenAlex
counts.

Scripts that call external services, and therefore need keys in `.env` (template in `.env.example`):
`scripts/census_harvest.py` and `scripts/fetch_abstracts.py` (OpenAlex), `scripts/trend_counts.py` (OpenAlex counts
for Fig. 1a), the harness (`harness/run_queue.py`, `harness/tierb_runner.py`, the adapters) for new re-executions, and the
instrument-use adapters (`scripts/instrument_restaurant.py`, `scripts/instrument_privacypr.py`, with `scripts/instrument_lib.py`).
The deposit screen (`scripts/instrument_screen_*.py`), `scripts/instrument_download.py` and `scripts/instrument_privacypr_fetch.py`
read public DataCite, Zenodo and GitHub records without a model key. Supplementary Fig. S1 is exported from
`figures/flow_diagram.pptx` (`scripts/flow_figure_pptx.py`, then `scripts/pptx_export.py`, which needs PowerPoint).
Re-running a paper spends money and, for retired identifiers, is no longer possible; the harness is included so that the
procedure is inspectable and reusable for other models.

## The re-execution harness in one paragraph

Each prompt-level paper has a configuration (`harness/tierb/configs/<Wid>.json`) that names the model snapshot, the
generation parameters as printed in the paper, the item source, the prompt template, the parser and the metric, plus an
optional hook (`harness/tierb/hooks/<Wid>.py`) for paper-specific loading, parsing or scoring. `tierb_runner.py`
prepares the items, sends every request with a per-paper spending cap, archives request, response, latency, served
model and system fingerprint per call, parses and scores the replies, and writes `result.json` with bootstrap
intervals. `run_queue.py` runs a list of papers under a total cap and records spend in `budget_log.csv`. Successor
conditions reuse the same configuration on another model (`--model`, `--arm`); the same-snapshot control and the
seed-variance repeat reuse the archived request bodies unchanged (`--copy-from`), and the wording check rewords only the fixed
instruction text inside them (`--paraphrase p1|p2`, pairs in `harness/tierb/paraphrase/`). Repository-based papers have a claim
card (`harness/cards/`) and an adapter that runs the paper's own code with the pinned model; `scripts/tiera_successor.py` runs
an adapter unchanged on the designated replacement, redirecting its output directory and request bodies.

## Data and code availability

The census, the identifier list with retirement dates, the re-execution configurations and results, the successor
summaries, the outputs of the instrument-use case studies, the loss typology and the effort table are in this repository. The request-response archives are deposited
with their SHA-256 hashes on Zenodo (DOI [10.5281/zenodo.22995877](https://doi.org/10.5281/zenodo.22995877)). For one
benchmark whose terms forbid publishing item text, hashes and item identifiers are deposited instead; for the 60 of the 119
archived papers whose item sources carry an unknown or restrictive licence, and for the two third-party deposits re-coded in
the instrument-use case studies (review text collected from Google Maps, pull-request text from GitHub), the deposit replaces
the text of requests, replies and items by SHA-256 hashes and lengths and keeps every other field of every call (decisions in
`halflife/data/deposit_licence_decisions.csv` and the deposit's `LICENCE_DECISIONS.csv`).

## Changes since v1.0.5

- Instrument-use case studies (two deposited data sets re-coded on the original and a newer model, with grouping
  controls) and an item-level agreement analysis of the successor conditions: Fig. 5, Supplementary Note 5 and
  Supplementary Tables 50 to 52.
- Correction: the proportional-hazards check (`scripts/cox_checks.py`) scaled the Schoenfeld residuals with the
  cluster-robust covariance instead of the model-based one. Supplementary Table 21 and the residual plot
  (Supplementary Fig. S6b) were wrong in v1.0.1 to v1.0.5 and are corrected here; the hazard ratios (Supplementary
  Tables 7, 22 and 23) were not affected.
- The census counts of the extended (unconditional) census are stated as 58,588 papers from the retiring-identifier
  census plus 59,566 added by the extended search; 58,106 name only still-served identifiers.
- Figures carry no explanatory sentences inside the image; the flow diagram has a track for the instrument-use
  deposits; the protocol figure names batching in item P3.
- The Extended Data figures of the first version are Supplementary Figs S1 to S6; the title of the paper changed.
- v1.1.1: the call archives of the instrument-use case studies (1,532 calls in 11 runs, texts as hashes) are part of the
  Zenodo record and are listed in `halflife/data/deposit_manifest.csv`; the DataCite records of the deposit screen carry a
  marker where a depositor's description held a key-shaped string.

## Terms of service and ethics

Papers whose prompts are jailbreaks or harmful requests were not re-run on commercial APIs. Model outputs were not
used to train or distil any model. Authors of the re-executed papers were not contacted; every resolution came from the
published paper and its public repository. The same holds for the depositors of the instrument-use data sets, whose
records are CC BY 4.0 and whose texts are not redistributed here. Third-party code was used under its licence and is not redistributed;
figures re-plot reported numbers rather than reproduce published figures.

## Licence and citation

Code is under the MIT licence (`LICENSE`); data, figures and documents are under CC BY 4.0 (`LICENSE-data`), with the
exceptions stated there. Cite the paper and the Zenodo record; `CITATION.cff` carries the metadata and GitHub's
"Cite this repository" button reads it. Authors, affiliations, contributions and funding are listed in `AUTHORS.md`.

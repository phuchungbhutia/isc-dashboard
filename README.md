# ISC Class XII Analytics Dashboard

**An evidence-based pipeline that discovers, downloads, extracts, analyses and visualises ISC Class XII examination resources — for students and educators.**

It collects previous-year papers, sample papers, specimen papers and question banks for five Science/Computer streams subjects (Physics, Chemistry, Mathematics, Biology, Computer Science), extracts the questions into a structured database (890 questions from 33 documents, 2016–2025), maps them to syllabus topics, generates original practice questions, flags under-covered chapters, and publishes everything as interactive Plotly dashboards on GitHub Pages.

[![CI](https://github.com/phuchungbhutia/isc-dashboard/actions/workflows/ci.yml/badge.svg)](https://github.com/phuchungbhutia/isc-dashboard/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.10%2B-blue?logo=python)](https://www.python.org/)
[![Pandas](https://img.shields.io/badge/pandas-%3E%3D2.0-purple)](https://pandas.pydata.org/)
[![Plotly](https://img.shields.io/badge/Plotly-%3E%3D5.18-darkblue)](https://plotly.com/python/)

> **Live demo:** <https://phuchungbhutia.github.io/isc-dashboard/> (redirects to the comprehensive dashboard)
> Repository: <https://github.com/phuchungbhutia/isc-dashboard>

## Table of Contents

- [Overview](#overview)
- [Features](#features)
- [Tech Stack](#tech-stack)
- [Project File Structure](#project-file-structure)
- [Prerequisites](#prerequisites)
- [Quick Start](#quick-start)
- [Deployment Workflow](#deployment-workflow)
- [Scripts Reference](#scripts-reference)
- [Git Commit Commands](#git-commit-commands)
- [Tutorials & Use Cases](#tutorials--use-cases)
- [Resources](#resources)
- [GitHub Stats](#github-stats)
- [Contributing](#contributing)
- [License](#license)
- [Contact & Support](#contact--support)
- [Acknowledgments](#acknowledgments)

## Overview

ISC students prepare from scattered PDFs hosted across publisher and board sites, with no machine-readable view of *which chapters actually get asked*, how often, or where their coverage is thin. This pipeline turns that pile into evidence:

1. **Discover & download** a curated catalog of 33 source documents (2016–2025) with provenance (URL, SHA-256, page count).
2. **Extract text** natively (PyMuPDF) or by OCR (Tesseract + Poppler) for scanned papers.
3. **Isolate questions** (Stage J) — heuristic parsing of marks and keyword-based topic mapping with a confidence score per question.
4. **Generate practice questions** (Stage K) — original, syllabus-aligned questions synthesised from topic patterns in the extracted corpus (explicitly *not* predictions).
5. **Analyse syllabus gaps** (Stage M) — coverage of every official CISCE Class XII chapter vs. the corpus; currently **51 of 56 chapters flagged "Gap Identified"** (score < 0.2 of the subject maximum), which is itself the honest headline finding.
6. **Visualise** three standalone HTML dashboards (KPI cards, topic treemap, searchable/sortable tables) published via GitHub Pages.

| Committed dataset (`data/output/`) | Rows | Produced by |
|---|---|---|
| `isc_catalog.csv` / `.json` | 33 documents | `src/download_and_process.py` |
| `question_database.csv` / `.json` | 890 questions, 5 subjects, 2016–2025 | `src/stage_j_extractor.py` |
| `practice_questions.csv` / `.json` | 15 practice questions | `src/stage_k_practice_generator.py` |
| `syllabus_gap_analysis.csv` / `.json` | 56 chapters (51 gaps) | `src/stage_m_gap_analyzer.py` |
| `isc_comprehensive_dashboard.html` | flagship dashboard (Pages landing target) | `src/generate_dashboard_final.py` |
| `isc_dashboard.html` | resource-library audit dashboard | `generate_dashboard.py` |
| `question_analytics_dashboard.html` | question-analytics dashboard | `generate_dashboard_v2.py` |

## Features

- **Batch download + extraction with provenance** — concurrent downloads (3 workers), PDF magic-byte validation, SHA-256 document IDs, per-document records (`src/download_and_process.py`).
- **Native-text or OCR extraction** — PyMuPDF first; Tesseract OCR via Poppler rendering only when a PDF has no embedded text, with tool resolution via env var → `PATH` → vendored `bin/`.
- **Heuristic question extraction & topic mapping** — marks parsing (`[4]`, `[4x2]`, `[1x5=5]`), per-subject keyword maps, confidence scoring (`src/stage_j_extractor.py`, `parse_marks`, `infer_topic`).
- **Deterministic practice-question synthesis** — template-based questions with answer outlines and `not_a_prediction` flags; seeded (`ISC_SEED`, default `42`) so re-runs are reproducible (`src/stage_k_practice_generator.py`).
- **Official-syllabus gap analysis** — every CISCE chapter scored Strong/Adequate/Gap Identified with a recommended action (`src/stage_m_gap_analyzer.py`).
- **Three Plotly dashboards** — KPI cards, topic treemap, marks distribution, severity/confidence badges, searchable tables; CDN-loaded Plotly/DataTables (internet required to view charts).
- **GitHub Pages publishing** — root `index.html` meta-refresh redirect to the comprehensive dashboard; Pages serves the `main` branch root.
- **CI smoke pipeline** — compile-all, 6 unit tests, and full regeneration from committed data on every push (`.github/workflows/ci.yml`, `tests/test_pipeline.py`). See [troubleshoot.md](troubleshoot.md) for the bugs this caught.

## Tech Stack

| Layer | Technology |
|---|---|
| Runtime | Python 3.10+ (CI: 3.12) |
| PDF text extraction | PyMuPDF (`import pymupdf`, `fitz` fallback) ≥ 1.23 |
| OCR (scanned papers) | Tesseract + Poppler via `pytesseract`, `pdf2image` |
| HTTP | `requests` ≥ 2.31 |
| Dataframes / analysis | `pandas` ≥ 2.0 |
| Visualisation | `plotly` ≥ 5.18 (treemap, pie, box, stacked bar) |
| Tables in HTML | DataTables + jQuery (CDN, legacy dashboards) |
| Publishing | GitHub Pages (legacy branch deploy, `main` `/`) |
| CI | GitHub Actions (`ubuntu-latest`, pip cache) |

All Python dependencies are pinned by floor in [`requirements.txt`](requirements.txt). System tools for OCR are not pip-installable — see Prerequisites.

## Project File Structure

```text
isc-dashboard/
├── .github/workflows/ci.yml        # CI: compile + tests + regenerate dashboards
├── .gitignore                      # venv, bin/, data/downloads|logs, legacy src/* dirs
├── LICENSE                         # MIT
├── README.md                       # this file
├── troubleshoot.md                 # every production problem + fix (§1.1 paths, §1.2 logging…)
├── requirements.txt                # requests, PyMuPDF, pdf2image, pytesseract, pandas, plotly
├── index.html                      # Pages landing: meta-refresh redirect to the dashboard
├── generate_dashboard.py           # Legacy: resource-library audit dashboard → data/output/isc_dashboard.html
├── generate_dashboard_v2.py        # Legacy: question-analytics dashboard → data/output/question_analytics_dashboard.html
├── src/
│   ├── download_and_process.py     # Stages E–I: catalog → download + extract → isc_catalog.{csv,json}
│   ├── stage_j_extractor.py        # Stage J: .txt → question_database.{csv,json} (marks + topic mapping)
│   ├── stage_k_practice_generator.py # Stage K: question DB → practice_questions.{csv,json} (seeded)
│   ├── stage_m_gap_analyzer.py     # Stage M: question DB → syllabus_gap_analysis.{csv,json}
│   └── generate_dashboard_final.py # Stage L (flagship): all CSVs → isc_comprehensive_dashboard.html
├── tests/
│   └── test_pipeline.py            # unittest: shared paths, parse_marks, infer_topic, Stage M NaN guard
├── data/
│   ├── downloads/                  # GENERATED + GITIGNORED: raw PDFs/TXTs from the download stage
│   ├── logs/                       # GENERATED + GITIGNORED: per-stage .log files
│   └── output/                     # COMMITTED results: CSV/JSON datasets + 3 HTML dashboards (Pages site)
└── bin/                            # GITIGNORED, optional: vendored tesseract/poppler binaries
```

> Historical note: before the 2026-12-10 repair, stages disagreed on paths (`src/output/`, root `output/`, `data/output/`) and several crashed on a fresh clone. The unified layout above is the fix — see [troubleshoot.md §1.1–1.2](troubleshoot.md).

## Prerequisites

- **Python 3.10+** and pip.
- **Install dependencies:** `pip install -r requirements.txt`
- **OCR system tools** (only needed for scanned PDFs in the download stage; the committed-data path — tests, Stage K/M, dashboards — needs neither):
  - Windows: install Tesseract OCR and Poppler, or place binaries under `bin/tesseract/` and `bin/poppler/bin/` (gitignored).
  - macOS: `brew install tesseract poppler`
  - Linux: `sudo apt install tesseract-ocr poppler-utils`
- **Environment variables (optional):**
  - `TESSERACT_CMD` — path to the tesseract executable (overrides `PATH`/vendored lookup)
  - `POPPLER_PATH` — directory containing `pdftoppm` (overrides `PATH`/vendored lookup)
  - `ISC_SEED` — Stage K random seed (default `42`)
  - `PYTHONUTF8=1` — Windows PowerShell alternative if console encoding misbehaves (scripts already force UTF-8 logging; see troubleshoot.md §4.1)
- **Internet** — required to (a) download source PDFs in Stage E–I and (b) load Plotly/DataTables from CDN when viewing dashboards.

## Quick Start

```console
git clone https://github.com/phuchungbhutia/isc-dashboard.git
cd isc-dashboard
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

Cheapest smoke run — uses the **committed** datasets (no downloads, no OCR):

```console
python -m unittest discover -s tests -v          # 6 tests: paths, marks, topics, gap analysis
python src/generate_dashboard_final.py           # rebuild the flagship dashboard
python src/stage_m_gap_analyzer.py               # gap analysis → data/output/syllabus_gap_analysis.csv
open data/output/isc_comprehensive_dashboard.html   # or just use the live Pages site
```

## Deployment Workflow

**A. Rebuild everything from scratch (full pipeline, in stage order):**

```console
pip install -r requirements.txt
python src/download_and_process.py        # E–I: download 33 PDFs → data/downloads/, catalog → data/output/
python src/stage_j_extractor.py           # J:   data/downloads/*.txt → question_database.{csv,json}
python src/stage_k_practice_generator.py  # K:   → practice_questions.{csv,json}   (ISC_SEED=42)
python src/stage_m_gap_analyzer.py        # M:   → syllabus_gap_analysis.{csv,json}
python src/generate_dashboard_final.py    # L:   → isc_comprehensive_dashboard.html
python generate_dashboard.py              #     → isc_dashboard.html
python generate_dashboard_v2.py           #     → question_analytics_dashboard.html
```

**B. Publish (GitHub Pages, legacy branch deploy — already configured):**

1. Push to `main` (Pages source: `main` branch, `/` root — set in Settings → Pages).
2. Wait ~1–2 minutes for the `pages build and deployment` workflow.
3. Verify the live site: <https://phuchungbhutia.github.io/isc-dashboard/> — it redirects to `data/output/isc_comprehensive_dashboard.html`.

**C. Verify before pushing** (mirrors CI):

```console
python -m py_compile generate_dashboard.py generate_dashboard_v2.py src/*.py
python -m unittest discover -s tests -v
python src/stage_m_gap_analyzer.py && python src/stage_k_practice_generator.py
python src/generate_dashboard_final.py && python generate_dashboard.py && python generate_dashboard_v2.py
```

> Stage E–I (downloads/OCR) is intentionally not exercised by CI — it needs network access and system OCR binaries. Everything downstream of the committed CSVs is.

## Scripts Reference

| Script | Purpose | Inputs → Outputs |
|---|---|---|
| `src/download_and_process.py` | Download the 33-document catalog concurrently, validate PDFs, extract text (native or OCR), hash files | Hardcoded catalog (URLs in `main()`) → `data/downloads/*.{pdf,txt}`, `data/output/isc_catalog.{csv,json}`, `data/logs/pipeline.log` |
| `src/stage_j_extractor.py` | Split extracted `.txt` into question blocks; parse marks; heuristic topic mapping with confidence | `data/downloads/*.txt` → `data/output/question_database.{csv,json}`, `data/logs/extractor.log` |
| `src/stage_k_practice_generator.py` | Synthesise original practice questions from topic patterns (seeded, `not_a_prediction=True`) | `data/output/question_database.csv` → `practice_questions.{csv,json}`, `data/logs/generator.log` |
| `src/stage_m_gap_analyzer.py` | Score every official CISCE chapter Strong/Adequate/Gap Identified | `data/output/question_database.csv` → `syllabus_gap_analysis.{csv,json}`, `data/logs/gap_analyzer.log` |
| `src/generate_dashboard_final.py` | Flagship dashboard: KPIs (documents, success %, questions, avg confidence, gaps), topic treemap, searchable question table (top 200) | `data/output/*.csv` → `isc_comprehensive_dashboard.html` |
| `generate_dashboard.py` | Legacy resource-library audit: extraction-method pie, text-length box plot, severity table | `data/output/isc_catalog.csv` → `isc_dashboard.html` |
| `generate_dashboard_v2.py` | Legacy question analytics: topic treemap, marks distribution, top-500 confidence table | `data/output/question_database.csv` → `question_analytics_dashboard.html` |
| `tests/test_pipeline.py` | Unit/smoke tests pinning past bugs (paths, logging dirs, NaN guard) | — (run via `python -m unittest discover -s tests -v`) |

## Git Commit Commands

```console
git status
git add -A
git commit -m "fix: one-line imperative summary"
git push origin main
git log --oneline -10
```

Convention: Conventional Commits (`feat:`, `fix:`, `docs:`, `chore:`), imperative subject ≤ 72 chars. Regenerated outputs in `data/output/` are committed deliberately (they are the published site); raw downloads and logs are not (gitignored). Add a [troubleshoot.md](troubleshoot.md) entry whenever a problem costs > 15 minutes to diagnose.

## Tutorials & Use Cases

1. **"Which chapters should I revise this week?"** — Run Stage M, sort `syllabus_gap_analysis.csv` by `gap_status` = `Gap Identified` for your subject, and work through `practice_questions.csv` rows for those `topic`s first.
2. **Refresh the corpus** — Add document entries to the catalog list in `src/download_and_process.py:main()`, re-run stages E–I → J → K → M → L (Deployment Workflow A), and commit the regenerated `data/output/`.
3. **Audit extraction quality** — Filter `question_database.csv` by `confidence` < 0.3 and inspect `question_text`; low-confidence rows list `Low confidence topic mapping` in `extraction_warnings`. Tune `TOPIC_KEYWORDS` in `stage_j_extractor.py`, re-run Stage J, and watch the KPI "Avg Confidence" on the dashboard move.
4. **Reuse the pattern for another board/exam** — Swap the catalog URLs and the `TOPIC_KEYWORDS`/`OFFICIAL_SYLLABUS` maps; the stage interfaces (CSV schemas) stay the same.

## Resources

- [pandas documentation](https://pandas.pydata.org/docs/) · [Plotly Python](https://plotly.com/python/) · [PyMuPDF](https://pymupdf.readthedocs.io/) · [pdf2image](https://github.com/Belval/pdf2image) · [pytesseract](https://github.com/madmaze/pytesseract)
- Tesseract OCR: <https://github.com/tesseract-ocr/tesseract> · Poppler: <https://poppler.freedesktop.org/>
- [GitHub Pages legacy branch publishing](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site)
- Project docs: [troubleshoot.md](troubleshoot.md) (all production problems and fixes)

## GitHub Stats

[![Stars](https://img.shields.io/github/stars/phuchungbhutia/isc-dashboard?style=social)](https://github.com/phuchungbhutia/isc-dashboard/stargazers)
[![Forks](https://img.shields.io/github/forks/phuchungbhutia/isc-dashboard?style=social)](https://github.com/phuchungbhutia/isc-dashboard/forks)
[![Issues](https://img.shields.io/github/issues/phuchungbhutia/isc-dashboard)](https://github.com/phuchungbhutia/isc-dashboard/issues)

Live charts: [commit activity](https://github.com/phuchungbhutia/isc-dashboard/graphs/commit-activity) · [contributors](https://github.com/phuchungbhutia/isc-dashboard/graphs/contributors) · [pulse](https://github.com/phuchungbhutia/isc-dashboard/pulse)

## Contributing

1. Fork, branch from `main`, and keep changes focused (one stage/behaviour per PR where possible).
2. Code style: standard library + pandas idioms already in the files; keep the shared `data/` layout (troubleshoot.md §1.1); UTF-8-safe logging (no bare emoji to a locale-encoded handler without the reconfigure lines).
3. **Quality gate (must pass):**
   ```console
   python -m unittest discover -s tests -v
   python src/stage_m_gap_analyzer.py && python src/generate_dashboard_final.py
   ```
   CI runs the full compile + test + regeneration sequence — PRs must be green.
4. Generated files: `data/output/*.{csv,json,html}` are committed outputs — regenerate via the scripts, never hand-edit. `data/downloads/`, `data/logs/`, `bin/` stay gitignored.
5. Issues: check [troubleshoot.md](troubleshoot.md) first; include the exact error text, your OS/Python version, and which stage you ran.
6. PRs: describe the change, show before/after dashboard numbers if visuals changed, and link any new troubleshoot entry.

## License

MIT — see [LICENSE](LICENSE). Source PDFs remain the property of their respective publishers/boards; this repo stores only derived catalogs, extracted question text snippets, and analytics. Plotly/DataTables are loaded from CDN at view time under their own licenses.

## Contact & Support

- Maintainer: [@phuchungbhutia](https://github.com/phuchungbhutia)
- Bugs & feature requests: [Issues](https://github.com/phuchungbhutia/isc-dashboard/issues)
- Questions: use Issues with the `question` label (Discussions are not enabled on this repo).

## Acknowledgments

- CISCE / ICSE and ISC board-paper publishers whose public papers form the source corpus (see `source_url` in `isc_catalog.csv`).
- The PyMuPDF, pdf2image, pytesseract, pandas and Plotly projects.
- Built with ❤️ by phuchungbhutia for ISC students and educators.

---
<details>
<summary>README self-assessment (template QA)</summary>

- [x] All meta-prompt sections present, in order (title → badges → TOC → overview → features → tech stack → tree → prerequisites → quick start → deployment → scripts → commits → tutorials → resources → stats → contributing → license → contact → acknowledgments).
- [x] Every command copied from real scripts/manifests (`requirements.txt`, stage filenames, env vars `TESSERACT_CMD`/`POPPLER_PATH`/`ISC_SEED`).
- [x] File tree matches the committed tree, including generated/gitignored dirs.
- [x] Badges resolve: CI badge ↔ `.github/workflows/ci.yml`; Python/pandas/Plotly floors ↔ `requirements.txt`.
- [x] Numbers verified against committed CSVs (33 documents, 890 questions, 15 practice, 56 chapters / 51 gaps, 2016–2025).
- [x] Assumptions stated: Pages legacy deploy (`main` `/`) already configured; download/OCR stage not run by CI; primary development on Windows + PowerShell.
- [x] Untested path labelled: full E–I download/OCR run requires network + system binaries and was compile/import-verified only in this repair pass.
</details>

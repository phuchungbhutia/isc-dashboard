# Troubleshooting — ISC Class XII Analytics Dashboard

Every problem hit while building/running/verifying this pipeline, with cause and the fix that shipped.
Read this before debugging — most traps are environment-specific and repeat.

---

## 1. Setup & environment

### 1.1 Pipeline path split-brain: `src/output/` vs `output/` vs `data/output/`
- **Problem:** On a fresh clone the stages could not chain: the downloader wrote `src/output/isc_catalog.csv`, Stage J/K/M read `src/output/question_database.csv`, the two root dashboards read `output/*.csv` (which never exists), and only `generate_dashboard_final.py` read `data/output/*.csv`. Root run failed with `Catalog not found at ...\output\isc_catalog.csv`.
- **Cause:** Every script derived paths from its own `__file__` with a different depth (`src/`-local vs repo-root) and a different convention. There was no single agreed layout.
- **Fix:** One layout everywhere, rooted at the repo root — `data/downloads/` (raw, gitignored), `data/output/` (tracked results), `data/logs/` (gitignored), `bin/` (vendored OCR tools, gitignored):
  ```python
  PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # src/*.py
  OUTPUT_DIR = os.path.join(PROJECT_ROOT, "data", "output")
  ```
  Root scripts (`generate_dashboard*.py`) use `os.path.join(BASE_DIR, "data", "output", ...)`. Pinned by `tests/test_pipeline.py::TestSharedPaths`.

### 1.2 Fresh-clone crash: log `FileHandler` created before its directory
- **Problem:** `stage_j_extractor.py`, `stage_k_practice_generator.py` and `stage_m_gap_analyzer.py` died at import on a fresh clone:
  `FileNotFoundError: [Errno 2] No such file or directory: '...\src\logs\extractor.log'`
- **Cause:** `logging.basicConfig(handlers=[logging.FileHandler(os.path.join(LOG_DIR, ...)), ...])` ran at module scope, but `LOG_DIR` was never `os.makedirs`-ed (only the downloader created its dirs).
- **Fix:** Create the shared dirs **before** configuring logging, in every stage:
  ```python
  for _dir in (OUTPUT_DIR, LOG_DIR):
      os.makedirs(_dir, exist_ok=True)
  logging.basicConfig(...)
  ```

## 2. Dependencies

### 2.1 PyMuPDF `fitz` deprecation
- **Problem:** `FutureWarning: The 'fitz' API is deprecated and will be removed in a future. Use 'import pymupdf' instead.` (and `import fitz` fails outright on newer wheels).
- **Cause:** PyMuPDF ≥ 1.24 renamed the importable module to `pymupdf`; `fitz` is a legacy alias.
- **Fix:** Try the new name first, fall back to the old one:
  ```python
  try:
      import pymupdf as fitz
  except ImportError:  # PyMuPDF < 1.24
      import fitz
  ```

### 2.2 OCR binaries hardcoded to a Windows `bin/` layout
- **Problem:** Scanned-PDF OCR always looked for `bin/tesseract/tesseract.exe` and `bin/poppler/bin` relative to `src/` — broken on Linux/macOS and anywhere the tools are installed system-wide.
- **Cause:** No resolution order; vendored-binary paths baked in as the only option.
- **Fix:** Resolver: env var → `PATH` (`shutil.which`) → vendored `bin/` copy → bare name:
  ```python
  TESSERACT_CMD = _resolve_tool("tesseract", "TESSERACT_CMD",
      [os.path.join(BIN_DIR, "tesseract", "tesseract.exe"), ...])
  POPPLER_PATH = os.environ.get("POPPLER_PATH") or os.path.dirname(shutil.which("pdftoppm")) or ...
  ```
  `POPPLER_PATH` is the *directory* containing `pdftoppm` (what `pdf2image` expects) or `None` for PATH lookup. System packages: `apt install tesseract-ocr poppler-utils` / `brew install tesseract poppler`.

### 2.3 pandas `rename(inplace=True)` deprecation
- **Problem:** `Pandas4Warning: The inplace keyword in DataFrame.rename is deprecated and will be removed in a future version (PDEP-8).`
- **Cause:** pandas is removing `inplace` on `rename` (copy-on-write everywhere).
- **Fix:** `display_df = display_df.rename(columns={...})` in `generate_dashboard.py`.

## 3. Build & CI

### 3.1 No CI, no tests — regressions shipped silently
- **Problem:** The repo had no workflow and no tests; the path/logging/live-site bugs above reached `main` undetected.
- **Fix:** `.github/workflows/ci.yml` compiles every script, runs `tests/test_pipeline.py` (6 tests), then regenerates Stage M/K + all three dashboards from the committed CSVs and asserts the outputs are non-empty. The download/OCR stage is deliberately **not** run in CI (network + system OCR binaries); it is compile/import-checked only.

## 4. Runtime

### 4.1 Emoji in log lines crash cp1252 consoles
- **Problem:** Stages printed `--- Logging error ---` tracebacks ending in
  `UnicodeEncodeError: 'charmap' codec can't encode character '\u2705' in position 33` on Windows consoles (cp1252). Logging swallows the record, so output was lost/noisy rather than fatal — still a bug.
- **Cause:** Log messages contain ✅/⚠️; the default `StreamHandler`/`FileHandler` encoding follows the locale.
- **Fix:** In every script, before `logging.basicConfig`:
  ```python
  sys.stdout.reconfigure(encoding="utf-8", errors="replace")
  sys.stderr.reconfigure(encoding="utf-8", errors="replace")
  ```
  and `logging.FileHandler(..., encoding="utf-8")`. (On PowerShell 5.1, `$env:PYTHONUTF8="1"` is an alternative for ad-hoc runs.)

### 4.2 Stage M: empty subject poisons every score with NaN
- **Problem:** For a subject with zero mapped questions, `coverage_score` came out `NaN`, so `syllabus_gap_analysis.json` contained invalid-JSON `NaN` values.
- **Cause:** `subject_df.groupby(...).size().max()` on an empty frame returns `NaN`, and `NaN == 0` is `False`, so the divide-by-zero guard never fired.
- **Fix:**
  ```python
  sizes = subject_df.groupby("official_chapter").size()
  max_questions_in_subject = int(sizes.max()) if not sizes.empty else 0
  ```
  Pinned by `TestStageMEmptySubject`.

### 4.3 Dashboard charts assembled by splitting HTML on `</div>`
- **Problem:** `generate_dashboard.py` / `generate_dashboard_v2.py` built two charts, concatenated their HTML, then placed them with `charts_html.split('</div>')[0]` / `[1]`.
- **Cause:** Any change in Plotly's wrapper markup silently truncates or misplaces a chart (and an `IndexError` waits if a chart ever renders without the expected divs).
- **Fix:** `generate_plotly_charts()` returns a **list** of chart divs; the template joins them:
  ```python
  {''.join(f'<div class="chart-box">{chart}</div>' for chart in charts)}
  ```

## 5. Data pipeline

### 5.1 Stage J needs `data/downloads/*.txt` — by design
- **Problem:** On a fresh clone Stage J logs `ERROR - No .txt files found in downloads/. Run the download pipeline first.` and exits (it no longer crashes — §1.2).
- **Cause:** Raw downloads are gitignored (large PDFs/TXTs); only the extracted CSVs/HTML in `data/output/` are committed. Run `src/download_and_process.py` first when you need to rebuild from scratch (needs network + OCR tools, §2.2).

### 5.2 Stage K output was non-deterministic
- **Problem:** Re-running Stage K produced a different practice set every time.
- **Cause:** `random.sample` / `random.choice` with no seed.
- **Fix:** `random.seed(int(os.environ.get("ISC_SEED", "42")))` at the start of `main()` — same input DB ⇒ same practice set; override with `ISC_SEED`.

### 5.3 Comprehensive dashboard KeyErrors on schema drift
- **Problem:** `generate_dashboard_final.py` indexed `estimated_marks`, `download_status`, `gap_status`, `subject`, … unconditionally; a partial/regenerated CSV without one column crashed generation.
- **Fix:** Column-presence guards in `load_data()` (fill defaults) and in the KPI block (`if "download_status" in df.columns`). Missing files already degraded to a warning + omitted widget.

## 6. QA & finishing

### 6.1 Verify on a fresh clone, not the working tree
- **Problem:** The working tree carried generated `src/output/`, `src/logs/` etc. from earlier runs, masking §1.1/§1.2.
- **Fix:** The Phase-7 fresh-clone check is now the CI job (§3.1) plus the local sequence: `py_compile` all scripts → `python -m unittest discover -s tests -v` → run Stage M/K + all dashboards → assert outputs non-empty. Do this in a *separate* clone before trusting a fix.

## 7. Publishing & repo

### 7.1 Bare `output/` in `.gitignore` hides `data/output/`
- **Problem:** Adding `output/` to `.gitignore` also ignores **new** files under `data/output/` (patterns without a slash match at any depth) — `syllabus_gap_analysis.csv/json` silently never staged. (Already-tracked files stay tracked, which makes this easy to miss.)
- **Fix:** Root-anchor it: `/output/`, and keep `src/output/` etc. for legacy dirs only.

### 7.2 Live landing page served a literal PowerShell heredoc
- **Problem:** `https://phuchungbhutia.github.io/isc-dashboard/` rendered raw text starting with `@'` and ending with `'@ | Out-File -FilePath "index.html" -Encoding utf8`. The "redirect" was never a valid web page.
- **Cause:** The file was committed with the authoring shell command still inside it (the heredoc delimiters were saved as content).
- **Fix:** Rewrote `index.html` as a clean HTML meta-refresh + JS redirect page. CI asserts the first bytes are `<!DOCTYPE html` and that the heredoc marker is absent. Remember: **GitHub Pages serves the committed tree**, so verify the live URL after every Pages-affecting push.

---

*Last updated 2026-12-10 alongside the githubfixer repair pass (path unification, fresh-clone crash fixes, CI). Add an entry whenever a problem costs more than 15 minutes to diagnose.*


---

## 8. githubfixer verification pass (2026-12-12)

### 8.1 Thin lint workflow added alongside the full CI pipeline
- **Problem:** CI existed (`.github/workflows/ci.yml`) but there was no lightweight `lint.yml` gate; syntax regressions only surfaced inside the full pipeline run.
- **Cause:** the original repair pass optimised for one comprehensive workflow.
- **Fix:** added `.github/workflows/lint.yml` (byte-compile plus the existing the existing unit/smoke tests) so a fast, focused check runs on every push and pull request next to the full pipeline, which still regenerates outputs.
- Re-verified in the 2026-12-12 githubfixer pass across all 11 assigned repositories; see the lint workflow runs for the live result.

# LeadHarvest

[![Tests](https://github.com/makslogvinovsky-hub/leadharvest/actions/workflows/tests.yml/badge.svg)](https://github.com/makslogvinovsky-hub/leadharvest/actions/workflows/tests.yml)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

A resilient command-line scraper that collects catalog data into clean, ready-to-use Excel reports.

LeadHarvest is built to behave like a real internal data-collection tool: it fetches pages politely, checks `robots.txt` before scraping, paginates through a catalog, survives interruptions without losing or duplicating data, and writes a clean, validated Excel workbook — all with plain-language logs a non-programmer could follow.

## Overview

Point LeadHarvest at a supported site adapter and a page count, and it will:

1. Check that site's `robots.txt` before making any content request.
2. Fetch each catalog page politely (custom User-Agent, timeout, retries, delay between requests).
3. Parse each page into structured records.
4. Deduplicate records by a stable key (product URL).
5. Save progress after every page, so the run can be safely interrupted and resumed.
6. Export everything to a clean Excel workbook with a results sheet and a summary sheet.
7. Write a human-readable log of what happened.

## Features

- **Polite, resilient fetching** — custom User-Agent, request timeout, exponential backoff with jitter on transient failures (timeouts, connection errors, 5xx, 429), fail-fast on blocked responses (401/403).
- **Robots.txt awareness** — a dedicated pre-flight check; scraping is refused with a clear message and a distinct exit code if disallowed.
- **Adapter architecture** — site-specific parsing is isolated behind a small shared interface, so adding a new site means writing one adapter, not touching the core pipeline.
- **Page-atomic resume** — progress is only advanced once a page has been fully fetched, parsed, deduplicated, and saved. Interrupting the process (Ctrl+C, crash, closed terminal) never leaves partial or duplicate data; `--resume` always restarts cleanly at the next unfinished page.
- **Stable deduplication** — records are deduplicated by product URL, both within a run and across resumed runs.
- **Clean Excel output** — a `Results` sheet (frozen header, auto-filter, readable column widths) plus a `Summary` sheet (total records, duplicates skipped, records with empty required fields, completion timestamp).
- **Readable logs** — a plain-language log file next to your output, understandable without any programming background.
- **Fixture-based tests** — core logic (parsing, dedupe, resume, Excel export) is tested against saved HTML fixtures; a test-suite guard actively blocks any accidental real network call.

## Why This Project Exists

LeadHarvest is a portfolio project meant to demonstrate practical, production-style engineering habits on a small, honest scope: careful HTTP behavior, resumability, deduplication correctness, clear operator-facing UX, and a testable core — not a framework, not a general-purpose scraping platform. It deliberately stays small rather than over-engineered; see [Roadmap](#roadmap) for ideas that were intentionally left out.

## Tech Stack

- **Python** 3.10+
- **httpx** — HTTP client (retries, timeouts, custom headers)
- **beautifulsoup4** — HTML parsing
- **typer** — CLI framework
- **openpyxl** — Excel (`.xlsx`) generation
- **pytest** — test runner
- stdlib `logging` for run logs
- A plain JSON file for resume/progress state (no database)

Deliberately **not** used: Selenium, Playwright, GUI frameworks, proxy rotation, databases, queues, cloud services, authentication, background workers, dashboards, plugin systems. See [Roadmap](#roadmap) for where some of these could fit as future, explicitly-opted-into work.

## Installation

```bash
git clone <this-repo-url>
cd leadharvest
pip install -e ".[dev]"
```

This installs LeadHarvest in editable mode along with `pytest` for running the test suite.

### Running the CLI

**Primary (verified on Windows):**

```bash
python -m leadharvest scrape --site books --pages 10 --out result.xlsx
```

The `leadharvest` console script is also installed by `pip install -e .`, and works the same way on most systems:

```bash
leadharvest scrape --site books --pages 10 --out result.xlsx
```

On some Windows setups the console-script directory isn't on `PATH` by default, so `python -m leadharvest` is documented here as the primary, always-reliable invocation. If your `python` doesn't resolve to a real interpreter (Windows Store alias stubs are a known culprit), try `py -3 -m leadharvest` instead.

## Usage

```
python -m leadharvest scrape [OPTIONS]

Options:
  --site TEXT      Which site adapter to use, e.g. 'books'.  [required]
  --pages INTEGER  How many catalog pages to scrape.  [required]
  --out TEXT       Path to the Excel file to write, e.g. result.xlsx.  [required]
  --resume         Continue a previously interrupted run instead of starting fresh.
  --delay FLOAT    Seconds to wait between page requests (politeness delay).  [default: 1.0]
  --verbose        Show detailed log output in the console.
```

Exit codes:

| Code | Meaning |
|---|---|
| 0 | Success (including the no-op case where a completed run already satisfies the request) |
| 1 | A hard failure occurred (network exhausted retries, unexpected error, etc.) |
| 2 | Scraping was refused because `robots.txt` disallows it |

## Example Commands

Scrape 10 pages fresh:

```bash
python -m leadharvest scrape --site books --pages 10 --out result.xlsx
```

Resume an interrupted run:

```bash
python -m leadharvest scrape --site books --pages 10 --out result.xlsx --resume
```

Scrape with a longer politeness delay and verbose console output:

```bash
python -m leadharvest scrape --site books --pages 5 --out result.xlsx --delay 2.0 --verbose
```

## Output Excel Format

Each run produces a single `.xlsx` workbook with two sheets:

**`Results`**

| Title | Price | Availability | Rating | Category | Product URL | Source Site | Scraped At |
|---|---|---|---|---|---|---|---|

- Frozen header row (`A2`), so the header stays visible while scrolling.
- Auto-filter enabled across the full data range.
- Readable, fixed column widths.
- One row per unique scraped record.
- Price is a real number (not text), formatted `0.00` so it sums, sorts, and filters correctly.
- Scraped At is shown as a short `YYYY-MM-DD HH:MM UTC` string (the progress JSON keeps full ISO precision).
- The Category column is only included when at least one item actually has a category — an adapter that never populates it (like the books demo adapter) won't produce a column of repeated placeholder text.

**`Summary`**

| Metric | Value |
|---|---|
| Total records | ... |
| Duplicates skipped | ... |
| Records with empty required fields | ... |
| Scrape completed at | ... |

The workbook is regenerated from the progress state after every completed page — it's a disposable rendering of the JSON state file, never hand-edited or incrementally patched.

A real example is committed at [`examples/sample_output.xlsx`](examples/sample_output.xlsx).

## Resume Mode

Progress is saved to `<out>.progress.json` next to your output file after every completed page. This file is the single source of truth for what has been collected; the `.xlsx` is just a rendering of it. Pages are committed atomically — a page's data is only counted as done once it has been fetched, parsed, deduplicated, merged, and saved — so an interruption mid-page simply means that page is re-fetched on resume. Nothing is ever double-counted.

Exact behavior, by flag and by what's on disk:

| `--resume`? | State file found? | Behavior |
|---|---|---|
| No | None | Fresh run, starts at page 1. |
| No | `in_progress` | Warns that incomplete progress exists and would be discarded, then starts fresh anyway (use `--resume` to continue it instead). |
| No | `completed` | Warns that a completed run exists and would be overwritten, then starts fresh anyway. |
| Yes | None | Not an error — logs "no previous progress found," starts a new scrape from page 1. |
| Yes | `in_progress` | Continues from `completed_pages + 1`. If `--pages` differs from the saved target, adopts the larger value (never shrinks below pages already done). |
| Yes | `completed` | No-op: prints the completion summary and exits 0 with zero network requests. |

`.progress.json` and `.log` files are gitignored — they are run-specific artifacts, not project files.

## Logging

Every run writes a log file at `<out>.log`, alongside your Excel output, and also prints to the console. Log lines are plain, non-technical sentences — for example:

```
Started scraping books catalog.
Requested pages: 10. Output file: result.xlsx.
Page 1 processed: 20 items found, 0 duplicates skipped.
Progress saved. You can resume this run with --resume.
Scraping completed: 200 unique records saved to result.xlsx.
```

Pass `--verbose` to also see per-request fetch attempts in the console (useful for diagnosing slow or flaky connections). Regardless of `--verbose`, if something unexpected goes wrong, the console only ever shows a plain-language message and a suggestion to retry with `--resume` — full technical detail (tracebacks) is written to the log file only, never to the console.

## Testing

```bash
pytest -q
```

- Tests cover core logic only: HTML parsing (via saved fixtures), deduplication, resume state save/load and all six resume-matrix cases, and Excel export structure (sheets, auto-filter, frozen header, summary content).
- Tests never make real network calls. A `pytest` fixture in `tests/conftest.py` patches the HTTP client to raise loudly if any test attempts one — accidental network use fails the test instead of silently hitting a live site.
- The Typer CLI layer itself is exercised manually (see the commit history for verified interrupt/resume runs) rather than exhaustively unit-tested, per this project's testing rules.

## Ethical Scraping

- **`books.toscrape.com`** is a public site built specifically for scraping practice — it exists to be scraped, and no other real-world site is targeted by the included adapter.
- **`robots.txt` is checked before any content request**, via a dedicated pre-flight step. If it explicitly disallows the target path, LeadHarvest stops immediately with a clear message and exits with code 2 — it does not scrape anyway.
- **Fail-open caveat:** if `robots.txt` itself cannot be retrieved due to a transient network problem, LeadHarvest logs a clear warning and proceeds, rather than treating a temporary hiccup as a hard block. A `robots.txt` that returns 404 is treated as "no restrictions published," per common convention, and also allows scraping.
- **A polite delay** (`--delay`, default 1 second) is applied between page requests by default, and a custom, identifiable User-Agent is sent with every request.
- **Before pointing LeadHarvest (or any scraper) at a site you don't control, check that site's terms of service and `robots.txt` yourself.** Respecting `robots.txt` is a courtesy, not a legal guarantee that scraping is permitted.

## Project Structure

```
leadharvest/
├── CLAUDE.md                  # Durable project rules for AI-assisted development
├── README.md
├── pyproject.toml
├── .gitignore
├── leadharvest/
│   ├── __init__.py
│   ├── __main__.py            # `python -m leadharvest` entry point
│   ├── cli.py                 # Typer CLI: wires everything together
│   ├── fetcher.py             # Polite HTTP fetch layer (UA, timeout, retries)
│   ├── robots.py              # robots.txt pre-flight check
│   ├── logger.py              # Central logging setup
│   ├── models.py               # Item dataclass (shared record shape)
│   ├── pagination.py          # Site-agnostic fetch -> parse loop, page by page
│   ├── resume.py               # Progress state + resume decision matrix
│   ├── dedupe.py               # Stable-key deduplication
│   ├── excel_exporter.py      # Results + Summary sheet generation
│   └── adapters/
│       ├── __init__.py
│       ├── base.py             # Shared adapter interface
│       └── books.py            # books.toscrape.com adapter
├── tests/
│   ├── conftest.py             # Network-call guard fixture
│   ├── fixtures/
│   │   ├── books_page_1.html
│   │   └── books_page_2.html
│   ├── test_books_adapter.py
│   ├── test_dedupe.py
│   ├── test_resume.py
│   └── test_excel_exporter.py
├── examples/
│   └── sample_output.xlsx      # Real output from a documented 3-page run
└── assets/
    └── screenshots/            # See Screenshots below
```

## Screenshots

A real run of the demo command, output captured verbatim:

```
python -m leadharvest scrape --site books --pages 3 --out demo.xlsx
```

![Terminal output of a 3-page demo scrape](assets/screenshots/terminal_demo.svg)

The generated workbook, with frozen header row and auto-filter enabled:

![Excel output showing the Results sheet](assets/screenshots/excel_output.png)

## Roadmap

Ideas intentionally **not** implemented in this MVP, kept here as future possibilities rather than committed plans:

- A Playwright-based adapter for JavaScript-rendered catalog sites.
- Optional proxy support, scoped to legitimate enterprise use (e.g. scraping through a company's own outbound proxy for internal compliance reasons) — not for anonymization or ban evasion.
- Additional site adapters beyond the books.toscrape.com demo.
- A CSV export option alongside the Excel workbook.
- `ruff`/`black` tooling for automated formatting and linting.

## Notes

- The `category` field is left as `None` for the books adapter: the catalog listing pages don't expose category, and fetching it would require one extra request per book. Kept out to keep the demo adapter's request volume low and its logic simple — and the Excel exporter omits the Category column entirely rather than show a fabricated placeholder.
- End-of-catalog detection relies on the site returning HTTP 404 for a page past the last one, rather than parsing "Page X of Y" text — this keeps pagination logic uniform with the fetcher's existing error signaling.
- This project targets Windows, macOS, and Linux equally at the code level; the "verified on Windows" invocation note above reflects where this specific build was tested, not a platform limitation.
- Pairs well with [DataScrub](https://github.com/makslogvinovsky-hub/datascrub) — harvest the data, then clean and analyze it.

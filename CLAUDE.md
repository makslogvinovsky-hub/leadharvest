# CLAUDE.md — LeadHarvest Project Rules

These are the durable rules for working on this project. They apply to every session, not just the one that created them.

## Project Goal

LeadHarvest is a resilient CLI scraper that collects catalog data into clean Excel reports. It is a GitHub portfolio project meant to demonstrate practical engineering: polite HTTP fetching, robots.txt awareness, pagination, resumable scraping, deduplication, clean Excel export, readable logs, and testable architecture. It must look like a real internal data-collection tool — focused, complete, reliable — not a student demo, and not over-engineered.

## Tech Stack

- Python, `httpx` (HTTP), `beautifulsoup4` (parsing), `typer` (CLI), `openpyxl` (Excel export), `pytest` (tests), stdlib `logging`, a plain JSON file for resume/progress state.
- Forbidden in this project: Selenium, Playwright, GUI frameworks, proxy rotation, databases, queues, cloud services, authentication, background workers, dashboards, plugin systems. These may only be mentioned in the README Roadmap as future ideas — never implemented.
- No network calls in tests, ever.

## Architecture Conventions

- Core scraping logic (fetching, pagination loop, dedupe, resume, Excel export, logging) is site-agnostic and lives outside `adapters/`.
- Site-specific parsing logic lives in `adapters/`, implementing a shared base adapter interface (`adapters/base.py`).
- The demo adapter (`adapters/books.py`) targets books.toscrape.com and must stay simple and reliable — do not overbuild it.
- Prefer plain functions and small, direct modules over frameworks or plugin systems. Avoid unnecessary abstractions — three similar lines beat a premature abstraction.
- The progress/resume JSON file is the single source of truth for what has been collected; the Excel output is a disposable rendering of it, regenerated on each page commit.

## Language Conventions

- README, CLI text, code comments, and docstrings must all be in English.
- CLI messages must be understandable to non-programmers — plain language, no jargon, no stack traces surfaced to the user.

## Workflow Rules

- Work in stages. Each stage should leave the project in a working, checkable state.
- After every working stage: run or check the project (smoke test, or `pytest -q` if tests exist for that stage), briefly summarize the files changed, and create a meaningful git commit before moving to the next stage.
- If an error occurs: first explain the fix plan briefly, then patch only what is necessary. Do not rewrite an entire file to fix a small, localized issue.
- Avoid over-engineering: build only what the current stage/spec requires, not hypothetical future needs.

## Testing Rules

- Test only core logic: HTML parsing (via saved fixtures), deduplication, resume state save/load and resume-after-partial-progress behavior, and Excel export structure (sheets, auto-filter, frozen header).
- Tests must never make real network calls. Use saved HTML fixtures in `tests/fixtures/` instead of live requests.
- Do not exhaustively test the Typer CLI layer — focus test effort on business logic.

## Ethical Scraping

- Respect `robots.txt`: check it before scraping the target site via a dedicated check step. If scraping is disallowed, fail gracefully with a clear message and a distinct exit code — do not scrape anyway.
- If `robots.txt` itself is unreachable (network hiccup), fail open: log a clear warning and proceed, since a transient network issue checking robots.txt shouldn't make the whole tool unusable. Document this caveat in the README's Ethical Scraping section.
- Use a custom User-Agent and a polite delay between requests by default.
- Document ethical scraping behavior (robots.txt respect, polite delays, demo/practice purpose of the target site, advice to check site terms before scraping) in the README.

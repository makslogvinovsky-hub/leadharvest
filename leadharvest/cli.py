"""LeadHarvest command-line interface."""

import logging

import typer

from leadharvest.adapters.books import BooksAdapter
from leadharvest.dedupe import dedupe
from leadharvest.excel_exporter import export_to_excel
from leadharvest.fetcher import FetchError
from leadharvest.logger import setup_logging
from leadharvest.pagination import iter_pages
from leadharvest.resume import STATUS_COMPLETED, ProgressState, StateCorruptedError, plan_resume
from leadharvest.robots import RobotsDisallowedError
from leadharvest.robots import check as robots_check

ADAPTERS = {"books": BooksAdapter}

EXIT_OK = 0
EXIT_ERROR = 1
EXIT_ROBOTS_DISALLOWED = 2

app = typer.Typer(add_completion=False, help="A resilient CLI scraper that collects catalog data into clean Excel reports.")


@app.callback()
def _callback() -> None:
    """A resilient CLI scraper that collects catalog data into clean Excel reports."""


@app.command()
def scrape(
    site: str = typer.Option(..., "--site", help="Which site adapter to use, e.g. 'books'."),
    pages: int = typer.Option(..., "--pages", help="How many catalog pages to scrape."),
    out: str = typer.Option(..., "--out", help="Path to the Excel file to write, e.g. result.xlsx."),
    resume: bool = typer.Option(False, "--resume", help="Continue a previously interrupted run instead of starting fresh."),
    delay: float = typer.Option(1.0, "--delay", help="Seconds to wait between page requests (politeness delay)."),
    verbose: bool = typer.Option(False, "--verbose", help="Show detailed log output in the console."),
) -> None:
    """Scrape a catalog site and save the results to an Excel file."""
    setup_logging(out, verbose)
    cli_logger = logging.getLogger("leadharvest.cli")

    try:
        _run_scrape(site, pages, out, resume, delay, cli_logger)
    except typer.Exit:
        raise
    except Exception as exc:
        cli_logger.error("Unexpected error during scraping: %s", exc)
        logging.getLogger("leadharvest.file_only").exception("Full technical details:")
        typer.echo(
            "Something unexpected went wrong and scraping was stopped. "
            "See the log file next to your output for technical details. "
            "If progress was saved, you can try again with --resume."
        )
        raise typer.Exit(code=EXIT_ERROR)


def _run_scrape(site: str, pages: int, out: str, resume: bool, delay: float, cli_logger: logging.Logger) -> None:
    if site not in ADAPTERS:
        typer.echo(f"Unknown site '{site}'. Available sites: {', '.join(ADAPTERS)}.")
        raise typer.Exit(code=EXIT_ERROR)
    adapter = ADAPTERS[site]()

    cli_logger.info("Started scraping %s catalog.", site)
    cli_logger.info("Requested pages: %d. Output file: %s.", pages, out)

    try:
        existing_state = ProgressState.load(out)
    except StateCorruptedError as exc:
        if resume:
            cli_logger.error(str(exc))
            typer.echo(
                "The saved progress file is damaged and can't be used to resume. "
                "Delete the '<out>.progress.json' file next to your output and run "
                "the command again without --resume to start over."
            )
            raise typer.Exit(code=EXIT_ERROR)
        cli_logger.warning("The previous progress file is unreadable and will be ignored; starting fresh.")
        existing_state = None

    decision = plan_resume(resume, existing_state, pages, site)

    if decision.action == "site_mismatch":
        cli_logger.error(decision.message)
        raise typer.Exit(code=EXIT_ERROR)

    if decision.message:
        if decision.action in ("fresh_warn_in_progress", "fresh_warn_completed"):
            cli_logger.warning(decision.message)
        else:
            cli_logger.info(decision.message)

    if decision.action == "already_complete":
        raise typer.Exit(code=EXIT_OK)

    if decision.action == "continue":
        state = decision.state
        cli_logger.info(
            "Resuming from page %d (%d of %d pages already completed).",
            decision.start_page, state.completed_pages, state.requested_pages,
        )
    else:
        state = ProgressState(site=site, out_path=out, requested_pages=decision.effective_pages, delay=delay)

    try:
        robots_check(adapter.page_url(1))
    except RobotsDisallowedError as exc:
        cli_logger.error(str(exc))
        typer.echo(
            "Scraping is not permitted by this site's robots.txt for this content. "
            "LeadHarvest will not proceed. No pages were fetched."
        )
        raise typer.Exit(code=EXIT_ROBOTS_DISALLOWED)

    seen_keys = {item["product_url"] for item in state.items}

    try:
        for page_number, page_items in iter_pages(adapter, decision.start_page, decision.effective_pages, delay):
            unique_items, duplicates = dedupe(page_items, seen_keys)
            state.items.extend(item.to_dict() for item in unique_items)
            state.completed_pages = page_number
            state.requested_pages = decision.effective_pages
            state.stats["total_items"] = len(state.items)
            state.stats["duplicates_skipped"] += duplicates
            state.save()
            export_to_excel(state.items, out, duplicates_skipped=state.stats["duplicates_skipped"])

            cli_logger.info(
                "Page %d processed: %d items found, %d duplicates skipped.",
                page_number, len(page_items), duplicates,
            )
            cli_logger.info("Progress saved. You can resume this run with --resume.")
    except FetchError as exc:
        cli_logger.error("Scraping stopped: %s", exc)
        typer.echo(
            f"Scraping stopped: {exc}\n"
            "Your progress has been saved. Run the same command with --resume to continue."
        )
        raise typer.Exit(code=EXIT_ERROR)

    state.status = STATUS_COMPLETED
    state.save()
    cli_logger.info("Scraping completed: %d unique records saved to %s.", len(state.items), out)


if __name__ == "__main__":
    app()

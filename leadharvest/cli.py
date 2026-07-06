"""LeadHarvest command-line interface."""

import typer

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
    typer.echo(
        f"[stub] site={site} pages={pages} out={out} resume={resume} delay={delay} verbose={verbose}\n"
        "Scraping logic is not implemented yet (Stage 1 skeleton)."
    )


if __name__ == "__main__":
    app()

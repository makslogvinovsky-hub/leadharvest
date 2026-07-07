from typer.testing import CliRunner

from leadharvest.cli import app
from leadharvest.resume import progress_path

runner = CliRunner()


def _write_corrupted_state(out_path: str) -> None:
    progress_path(out_path).write_text("{not valid json", encoding="utf-8")


def test_corrupted_state_without_resume_warns_and_starts_fresh(tmp_path, monkeypatch):
    out = str(tmp_path / "result.xlsx")
    _write_corrupted_state(out)

    monkeypatch.setattr("leadharvest.cli.robots_check", lambda url: None)
    monkeypatch.setattr("leadharvest.cli.iter_pages", lambda adapter, start, end, delay: iter(()))

    result = runner.invoke(app, ["scrape", "--site", "books", "--pages", "1", "--out", out])

    assert result.exit_code == 0
    assert "unreadable and will be ignored" in result.output


def test_corrupted_state_with_resume_errors_out(tmp_path, monkeypatch):
    out = str(tmp_path / "result.xlsx")
    _write_corrupted_state(out)

    monkeypatch.setattr("leadharvest.cli.robots_check", lambda url: None)
    monkeypatch.setattr("leadharvest.cli.iter_pages", lambda adapter, start, end, delay: iter(()))

    result = runner.invoke(app, ["scrape", "--site", "books", "--pages", "1", "--out", out, "--resume"])

    assert result.exit_code == 1
    assert "damaged" in result.output.lower()

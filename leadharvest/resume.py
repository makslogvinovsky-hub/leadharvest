"""Resume/progress state: a simple, human-readable JSON file that is the
single source of truth for what a scrape run has collected so far.

The Excel output is a disposable rendering of this state -- it is
regenerated from `items` on every page commit, so nothing ever needs to
read the .xlsx back to check for duplicates.
"""

import json
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

SCHEMA_VERSION = 1

STATUS_IN_PROGRESS = "in_progress"
STATUS_COMPLETED = "completed"


class StateCorruptedError(Exception):
    """Raised when a progress file exists but its contents are unreadable or invalid."""


def progress_path(out_path: str) -> Path:
    return Path(f"{out_path}.progress.json")


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass
class ProgressState:
    site: str
    out_path: str
    requested_pages: int
    delay: float
    completed_pages: int = 0
    status: str = STATUS_IN_PROGRESS
    started_at: str = field(default_factory=_now)
    updated_at: str = field(default_factory=_now)
    stats: Dict[str, int] = field(default_factory=lambda: {"total_items": 0, "duplicates_skipped": 0})
    items: List[Dict[str, Any]] = field(default_factory=list)
    schema_version: int = SCHEMA_VERSION

    def save(self) -> None:
        self.updated_at = _now()
        path = progress_path(self.out_path)
        path.write_text(json.dumps(asdict(self), indent=2), encoding="utf-8")

    @classmethod
    def load(cls, out_path: str) -> Optional["ProgressState"]:
        path = progress_path(out_path)
        if not path.exists():
            return None
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            data.pop("schema_version", None)
            return cls(**data)
        except (json.JSONDecodeError, TypeError) as exc:
            raise StateCorruptedError(f"Progress file '{path}' is unreadable or invalid: {exc}") from exc

    def delete(self) -> None:
        path = progress_path(self.out_path)
        if path.exists():
            path.unlink()


@dataclass
class ResumeDecision:
    """What the CLI should do, given --resume, any existing state, and the requested page count."""

    action: str  # "fresh_silent" | "fresh_warn_in_progress" | "fresh_warn_completed" | "fresh_no_previous" | "continue" | "already_complete" | "site_mismatch"
    message: Optional[str]
    start_page: int
    effective_pages: int
    state: Optional[ProgressState]  # state to continue from ("continue"), or None to start a new one


def plan_resume(
    resume: bool, existing: Optional[ProgressState], requested_pages: int, requested_site: str
) -> ResumeDecision:
    """Decide what to do for this run. See CLAUDE.md / README Resume Mode for the six-case matrix."""

    if not resume:
        if existing is None:
            return ResumeDecision("fresh_silent", None, 1, requested_pages, None)
        if existing.status == STATUS_IN_PROGRESS:
            message = (
                f"Found incomplete progress for '{existing.out_path}' "
                f"({existing.completed_pages} of {existing.requested_pages} pages done, "
                f"saved {existing.updated_at}). Starting fresh will discard that progress "
                f"and previously collected rows. Use --resume to continue it instead."
            )
            return ResumeDecision("fresh_warn_in_progress", message, 1, requested_pages, None)
        message = (
            f"Found a completed previous run for '{existing.out_path}' "
            f"({existing.stats['total_items']} records, finished {existing.updated_at}). "
            f"Starting fresh without --resume will re-scrape and overwrite it."
        )
        return ResumeDecision("fresh_warn_completed", message, 1, requested_pages, None)

    if existing is None:
        message = f"No previous progress found. Starting a new scrape from page 1."
        return ResumeDecision("fresh_no_previous", message, 1, requested_pages, None)

    if existing.site != requested_site:
        message = (
            f"The saved progress for '{existing.out_path}' belongs to site '{existing.site}', "
            f"but you requested '{requested_site}'. Use a different --out, or delete the "
            f"progress file to start fresh."
        )
        return ResumeDecision("site_mismatch", message, existing.completed_pages + 1, existing.requested_pages, None)

    if existing.status == STATUS_COMPLETED:
        message = (
            f"Previous run for '{existing.out_path}' already completed "
            f"({existing.stats['total_items']} records, {existing.completed_pages} pages, "
            f"finished {existing.updated_at}). Nothing to resume -- exiting without changes."
        )
        return ResumeDecision("already_complete", message, existing.completed_pages + 1, existing.requested_pages, existing)

    effective_pages = max(requested_pages, existing.requested_pages)
    message = None
    if requested_pages != existing.requested_pages:
        message = (
            f"Requested pages ({requested_pages}) differs from the saved run's target "
            f"({existing.requested_pages}). Continuing with {effective_pages} pages."
        )
    return ResumeDecision("continue", message, existing.completed_pages + 1, effective_pages, existing)

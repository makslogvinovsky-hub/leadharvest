"""Excel export: a Results sheet with all records, plus a Summary sheet
with validation info (totals, duplicates, empty required fields)."""

from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

from openpyxl import Workbook
from openpyxl.utils import get_column_letter

COLUMNS = [
    ("title", "Title", 40),
    ("price", "Price", 12),
    ("availability", "Availability", 16),
    ("rating", "Rating", 10),
    ("category", "Category", 18),
    ("product_url", "Product URL", 60),
    ("source_site", "Source Site", 14),
    ("scraped_at", "Scraped At", 28),
]

REQUIRED_FIELDS = ("title", "price", "product_url", "availability")


def _is_empty(value: Any) -> bool:
    return value is None or (isinstance(value, str) and not value.strip())


def export_to_excel(items: List[Dict[str, Any]], out_path: str, *, duplicates_skipped: int = 0) -> None:
    """Write `items` (dicts shaped like models.Item) to an Excel workbook at out_path."""
    wb = Workbook()
    results = wb.active
    results.title = "Results"
    results.append([label for _, label, _ in COLUMNS])

    empty_required_count = 0
    for item in items:
        results.append([item.get(key) for key, _, _ in COLUMNS])
        if any(_is_empty(item.get(key)) for key in REQUIRED_FIELDS):
            empty_required_count += 1

    results.freeze_panes = "A2"
    last_col_letter = get_column_letter(len(COLUMNS))
    last_row = len(items) + 1
    results.auto_filter.ref = f"A1:{last_col_letter}{last_row}"

    for idx, (_, _, width) in enumerate(COLUMNS, start=1):
        results.column_dimensions[get_column_letter(idx)].width = width

    summary = wb.create_sheet("Summary")
    summary.append(["Metric", "Value"])
    summary.append(["Total records", len(items)])
    summary.append(["Duplicates skipped", duplicates_skipped])
    summary.append(["Records with empty required fields", empty_required_count])
    summary.append(["Scrape completed at", datetime.now(timezone.utc).isoformat()])
    summary.column_dimensions["A"].width = 36
    summary.column_dimensions["B"].width = 30

    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    wb.save(out)

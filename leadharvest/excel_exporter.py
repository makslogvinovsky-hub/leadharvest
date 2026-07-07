"""Excel export: a Results sheet with all records, plus a Summary sheet
with validation info (totals, duplicates, empty required fields)."""

from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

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

PRICE_NUMBER_FORMAT = "0.00"
SCRAPED_AT_DISPLAY_FORMAT = "%Y-%m-%d %H:%M UTC"


def _is_empty(value: Any) -> bool:
    return value is None or (isinstance(value, str) and not value.strip())


def _active_columns(items: List[Dict[str, Any]]):
    """Drop columns no item actually populates, e.g. Category for adapters
    that don't collect it -- a column of repeated placeholder values reads
    as a defect, not data."""
    if items and all(item.get("category") is None for item in items):
        return [col for col in COLUMNS if col[0] != "category"]
    return COLUMNS


def _format_scraped_at(value: Optional[str]) -> Optional[str]:
    """Render the full ISO timestamp as a short, readable UTC display
    string for Excel only -- the saved progress JSON keeps full precision."""
    if not value:
        return value
    try:
        return datetime.fromisoformat(value).strftime(SCRAPED_AT_DISPLAY_FORMAT)
    except ValueError:
        return value


def export_to_excel(items: List[Dict[str, Any]], out_path: str, *, duplicates_skipped: int = 0) -> None:
    """Write `items` (dicts shaped like models.Item) to an Excel workbook at out_path."""
    wb = Workbook()
    results = wb.active
    results.title = "Results"

    columns = _active_columns(items)
    results.append([label for _, label, _ in columns])

    empty_required_count = 0
    for item in items:
        row = []
        for key, _, _ in columns:
            value = item.get(key)
            row.append(_format_scraped_at(value) if key == "scraped_at" else value)
        results.append(row)
        if any(_is_empty(item.get(key)) for key in REQUIRED_FIELDS):
            empty_required_count += 1

    results.freeze_panes = "A2"
    last_col_letter = get_column_letter(len(columns))
    last_row = len(items) + 1
    results.auto_filter.ref = f"A1:{last_col_letter}{last_row}"

    for idx, (_, _, width) in enumerate(columns, start=1):
        results.column_dimensions[get_column_letter(idx)].width = width

    price_col_index = next((i for i, (key, _, _) in enumerate(columns, start=1) if key == "price"), None)
    if price_col_index is not None:
        for row in results.iter_rows(min_row=2, min_col=price_col_index, max_col=price_col_index):
            for cell in row:
                if isinstance(cell.value, (int, float)):
                    cell.number_format = PRICE_NUMBER_FORMAT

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

from openpyxl import load_workbook

from leadharvest.excel_exporter import COLUMNS, export_to_excel
from leadharvest.models import Item


def make_items():
    return [
        Item(
            title="A Light in the Attic",
            price=51.77,
            availability="In stock",
            rating=3,
            category="Unknown",
            product_url="https://books.toscrape.com/catalogue/a-light-in-the-attic_1000/index.html",
            source_site="books",
            scraped_at="2026-01-01T00:00:00+00:00",
        ).to_dict(),
        Item(
            title="",
            price=None,
            availability="In stock",
            rating=4,
            category="Unknown",
            product_url="https://books.toscrape.com/catalogue/some-book_2/index.html",
            source_site="books",
            scraped_at="2026-01-01T00:00:00+00:00",
        ).to_dict(),
    ]


def test_export_creates_expected_sheets(tmp_path):
    out_path = tmp_path / "result.xlsx"
    export_to_excel(make_items(), str(out_path), duplicates_skipped=1)

    assert out_path.exists()
    wb = load_workbook(out_path)
    assert wb.sheetnames == ["Results", "Summary"]


def test_results_sheet_has_header_rows_and_autofilter(tmp_path):
    out_path = tmp_path / "result.xlsx"
    items = make_items()
    export_to_excel(items, str(out_path))

    wb = load_workbook(out_path)
    results = wb["Results"]

    header = [cell.value for cell in results[1]]
    assert header == [label for _, label, _ in COLUMNS]

    assert results.freeze_panes == "A2"
    assert results.auto_filter.ref == f"A1:H{len(items) + 1}"
    assert results.max_row == len(items) + 1

    first_data_row = [cell.value for cell in results[2]]
    assert first_data_row[0] == "A Light in the Attic"
    assert first_data_row[1] == 51.77


def test_summary_sheet_reports_expected_validation_info(tmp_path):
    out_path = tmp_path / "result.xlsx"
    export_to_excel(make_items(), str(out_path), duplicates_skipped=3)

    wb = load_workbook(out_path)
    summary = wb["Summary"]
    rows = {row[0].value: row[1].value for row in summary.iter_rows(min_row=2)}

    assert rows["Total records"] == 2
    assert rows["Duplicates skipped"] == 3
    assert rows["Records with empty required fields"] == 1
    assert rows["Scrape completed at"] is not None


def test_export_with_no_items_still_creates_valid_workbook(tmp_path):
    out_path = tmp_path / "empty.xlsx"
    export_to_excel([], str(out_path))

    wb = load_workbook(out_path)
    assert wb["Results"].max_row == 1
    assert wb["Results"].auto_filter.ref == "A1:H1"


def test_category_column_is_omitted_when_no_item_has_one(tmp_path):
    out_path = tmp_path / "result.xlsx"
    items = make_items()
    for item in items:
        item["category"] = None
    export_to_excel(items, str(out_path))

    wb = load_workbook(out_path)
    results = wb["Results"]
    header = [cell.value for cell in results[1]]
    assert "Category" not in header
    assert header == [label for key, label, _ in COLUMNS if key != "category"]
    assert results.auto_filter.ref == f"A1:G{len(items) + 1}"


def test_category_column_is_kept_when_at_least_one_item_has_one(tmp_path):
    out_path = tmp_path / "result.xlsx"
    export_to_excel(make_items(), str(out_path))

    wb = load_workbook(out_path)
    header = [cell.value for cell in wb["Results"][1]]
    assert "Category" in header


def test_price_cells_use_a_fixed_decimal_number_format(tmp_path):
    out_path = tmp_path / "result.xlsx"
    export_to_excel(make_items(), str(out_path))

    wb = load_workbook(out_path)
    results = wb["Results"]
    price_cell = results["B2"]
    assert price_cell.value == 51.77
    assert price_cell.number_format == "0.00"


def test_scraped_at_is_shown_as_a_short_utc_string(tmp_path):
    out_path = tmp_path / "result.xlsx"
    export_to_excel(make_items(), str(out_path))

    wb = load_workbook(out_path)
    results = wb["Results"]
    scraped_at_cell = results["H2"]
    assert scraped_at_cell.value == "2026-01-01 00:00 UTC"

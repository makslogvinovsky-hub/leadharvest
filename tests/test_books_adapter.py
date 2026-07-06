from pathlib import Path

from leadharvest.adapters.books import BooksAdapter

FIXTURES = Path(__file__).parent / "fixtures"


def load_fixture(name: str) -> str:
    return (FIXTURES / name).read_text(encoding="utf-8")


def test_parses_expected_number_of_items():
    adapter = BooksAdapter()
    html = load_fixture("books_page_1.html")
    items = adapter.parse_page(html, adapter.page_url(1))
    assert len(items) == 20


def test_parses_expected_fields_for_first_item():
    adapter = BooksAdapter()
    html = load_fixture("books_page_1.html")
    items = adapter.parse_page(html, adapter.page_url(1))
    first = items[0]

    assert first.title == "A Light in the Attic"
    assert first.price == 51.77
    assert first.availability == "In stock"
    assert first.rating == 3
    assert first.category == "Unknown"
    assert first.product_url == "https://books.toscrape.com/catalogue/a-light-in-the-attic_1000/index.html"
    assert first.source_site == "books"


def test_all_items_have_unique_product_urls_within_a_page():
    adapter = BooksAdapter()
    html = load_fixture("books_page_1.html")
    items = adapter.parse_page(html, adapter.page_url(1))
    urls = [item.product_url for item in items]
    assert len(urls) == len(set(urls))


def test_page_2_parses_and_differs_from_page_1():
    adapter = BooksAdapter()
    page1_items = adapter.parse_page(load_fixture("books_page_1.html"), adapter.page_url(1))
    page2_items = adapter.parse_page(load_fixture("books_page_2.html"), adapter.page_url(2))

    assert len(page2_items) == 20
    page1_urls = {item.product_url for item in page1_items}
    page2_urls = {item.product_url for item in page2_items}
    assert page1_urls.isdisjoint(page2_urls)

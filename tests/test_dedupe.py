from leadharvest.dedupe import dedupe
from leadharvest.models import Item


def make_item(url: str, title: str = "Some Book") -> Item:
    return Item(
        title=title,
        price=10.0,
        availability="In stock",
        rating=3,
        category="Unknown",
        product_url=url,
        source_site="books",
        scraped_at="2026-01-01T00:00:00+00:00",
    )


def test_no_duplicates_within_a_single_run():
    items = [make_item("https://a"), make_item("https://b"), make_item("https://c")]
    unique, skipped = dedupe(items)
    assert len(unique) == 3
    assert skipped == 0


def test_duplicates_within_a_single_run_are_skipped():
    items = [make_item("https://a"), make_item("https://b"), make_item("https://a")]
    unique, skipped = dedupe(items)
    assert [i.product_url for i in unique] == ["https://a", "https://b"]
    assert skipped == 1


def test_duplicates_against_pre_seeded_keys_are_skipped():
    seen = {"https://a"}
    items = [make_item("https://a"), make_item("https://b")]
    unique, skipped = dedupe(items, seen_keys=seen)
    assert [i.product_url for i in unique] == ["https://b"]
    assert skipped == 1
    assert seen == {"https://a", "https://b"}


def test_seen_keys_accumulate_across_calls():
    seen: set = set()
    dedupe([make_item("https://a")], seen_keys=seen)
    unique, skipped = dedupe([make_item("https://a"), make_item("https://b")], seen_keys=seen)
    assert [i.product_url for i in unique] == ["https://b"]
    assert skipped == 1

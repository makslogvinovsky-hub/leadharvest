"""Deduplication by a stable unique key (product URL)."""

from typing import Iterable, List, Optional, Set, Tuple

from leadharvest.models import Item


def dedupe(items: Iterable[Item], seen_keys: Optional[Set[str]] = None) -> Tuple[List[Item], int]:
    """Split `items` into (unique_items, duplicates_skipped_count).

    `seen_keys` may be pre-populated (e.g. from a resumed run) and is
    mutated in place to include every key accepted from `items`, so
    repeated calls across pages/runs keep deduplicating correctly.
    """
    if seen_keys is None:
        seen_keys = set()

    unique: List[Item] = []
    duplicates = 0

    for item in items:
        key = item.product_url
        if key in seen_keys:
            duplicates += 1
            continue
        seen_keys.add(key)
        unique.append(item)

    return unique, duplicates

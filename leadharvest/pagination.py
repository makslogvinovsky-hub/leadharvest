"""Site-agnostic pagination loop: fetch each page, parse it via the adapter.

Yields one page at a time so the caller (the CLI) can persist progress
after every page -- that page-atomic commit is what makes --resume safe.
"""

import logging
import time
from datetime import datetime, timezone
from typing import Iterator, List, Tuple

from leadharvest.adapters.base import SiteAdapter
from leadharvest.fetcher import NotFoundError, fetch
from leadharvest.models import Item

logger = logging.getLogger(__name__)


def iter_pages(adapter: SiteAdapter, start_page: int, end_page: int, delay: float = 1.0) -> Iterator[Tuple[int, List[Item]]]:
    """Fetch and parse catalog pages from start_page through end_page (inclusive).

    Stops early (without error) if the site runs out of pages before
    end_page is reached, which is signalled by an HTTP 404.
    """
    for page_number in range(start_page, end_page + 1):
        if page_number > start_page:
            time.sleep(delay)

        url = adapter.page_url(page_number)
        try:
            response = fetch(url)
        except NotFoundError:
            logger.info("Page %d not found -- reached the end of the catalog.", page_number)
            return

        page_items = adapter.parse_page(response.text, url)
        now = datetime.now(timezone.utc).isoformat()
        for item in page_items:
            item.scraped_at = now

        yield page_number, page_items

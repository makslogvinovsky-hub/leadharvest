"""Site-agnostic pagination loop: fetch each page, parse it via the adapter.

This module does not know about dedupe, resume, or Excel export -- it is
a thin orchestration layer that adapters and the CLI build on top of.
"""

import logging
import time
from datetime import datetime, timezone
from typing import List

from leadharvest.adapters.base import SiteAdapter
from leadharvest.fetcher import NotFoundError, fetch
from leadharvest.models import Item

logger = logging.getLogger(__name__)


def scrape_pages(adapter: SiteAdapter, pages: int, *, start_page: int = 1, delay: float = 1.0) -> List[Item]:
    """Fetch and parse up to `pages` catalog pages, starting at `start_page`.

    Stops early (without error) if the site runs out of pages before the
    requested count is reached, which is signalled by an HTTP 404.
    """
    all_items: List[Item] = []
    end_page = start_page + pages - 1

    for page_number in range(start_page, end_page + 1):
        if page_number > start_page:
            time.sleep(delay)

        url = adapter.page_url(page_number)
        try:
            response = fetch(url)
        except NotFoundError:
            logger.info("Page %d not found -- reached the end of the catalog.", page_number)
            break

        page_items = adapter.parse_page(response.text, url)
        now = datetime.now(timezone.utc).isoformat()
        for item in page_items:
            item.scraped_at = now

        logger.info("Page %d processed: %d items found.", page_number, len(page_items))
        all_items.extend(page_items)

    return all_items

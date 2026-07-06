"""Base interface that every site adapter must implement.

Core scraping logic (fetching, pagination, dedupe, resume, export) is
site-agnostic and lives outside this package. Adapters only know how to
build a page URL and parse that site's HTML into Item records.
"""

from abc import ABC, abstractmethod
from typing import List

from bs4 import BeautifulSoup

from leadharvest.models import Item


class SiteAdapter(ABC):
    """Contract a site adapter must fulfil."""

    #: Short machine name used with --site, e.g. "books".
    name: str

    @abstractmethod
    def page_url(self, page_number: int) -> str:
        """Return the URL for the given 1-indexed page number."""

    @abstractmethod
    def parse_page(self, html: str, page_url: str) -> List[Item]:
        """Parse a page's HTML into a list of Item records."""

    @staticmethod
    def _soup(html: str) -> BeautifulSoup:
        return BeautifulSoup(html, "html.parser")

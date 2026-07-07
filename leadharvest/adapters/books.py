"""Adapter for books.toscrape.com, a public demo/practice scraping target.

Deliberately simple: it only reads the flat catalogue pages
(catalogue/page-N.html). Category is left as None -- getting the real
category would require one extra request per book to that book's detail
page, which we skip to keep this demo adapter's request volume low and
its logic straightforward. The Excel exporter omits the Category column
entirely when it's None for every item, rather than show a column full
of a fabricated placeholder.
"""

import re
from typing import List
from urllib.parse import urljoin

from leadharvest.adapters.base import SiteAdapter
from leadharvest.models import Item

BASE_URL = "https://books.toscrape.com/catalogue/"

RATING_WORDS = {"One": 1, "Two": 2, "Three": 3, "Four": 4, "Five": 5}


class BooksAdapter(SiteAdapter):
    name = "books"

    def page_url(self, page_number: int) -> str:
        return urljoin(BASE_URL, f"page-{page_number}.html")

    def parse_page(self, html: str, page_url: str) -> List[Item]:
        soup = self._soup(html)
        items: List[Item] = []

        for card in soup.select("article.product_pod"):
            title_link = card.select_one("h3 a")
            title = title_link["title"].strip() if title_link and title_link.has_attr("title") else ""
            product_url = urljoin(page_url, title_link["href"]) if title_link else ""

            price_tag = card.select_one(".product_price .price_color")
            price = self._parse_price(price_tag.get_text() if price_tag else "")

            availability_tag = card.select_one(".product_price .instock.availability")
            availability = " ".join(availability_tag.get_text().split()) if availability_tag else None

            rating_tag = card.select_one("p.star-rating")
            rating = self._parse_rating(rating_tag)

            items.append(
                Item(
                    title=title,
                    price=price,
                    availability=availability,
                    rating=rating,
                    category=None,
                    product_url=product_url,
                    source_site=self.name,
                    scraped_at="",
                )
            )

        return items

    @staticmethod
    def _parse_price(text: str) -> float | None:
        digits = re.sub(r"[^0-9.]", "", text)
        return float(digits) if digits else None

    @staticmethod
    def _parse_rating(rating_tag) -> int | None:
        if not rating_tag:
            return None
        classes = rating_tag.get("class", [])
        for cls in classes:
            if cls in RATING_WORDS:
                return RATING_WORDS[cls]
        return None

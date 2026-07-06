"""Shared data shapes used across the core pipeline and adapters."""

from dataclasses import dataclass, asdict
from typing import Optional


@dataclass
class Item:
    """A single scraped catalog record."""

    title: str
    price: Optional[float]
    availability: Optional[str]
    rating: Optional[int]
    category: Optional[str]
    product_url: str
    source_site: str
    scraped_at: str

    def to_dict(self) -> dict:
        return asdict(self)

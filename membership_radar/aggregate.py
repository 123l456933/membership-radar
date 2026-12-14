"""Aggregation: group offers by product and compute honest price stats.

Design rules (the whole point of this project):

* The headline "lowest price" only ever comes from **verified in-stock**
  offers. Sold-out bait prices and unverified listings never win it.
* Sold-out offers sink to the bottom of every listing.
* Unverified (``unknown``) offers sit between the two and are labelled
  as such — visible, but excluded from lowest/median calculations.
* The median is computed over in-stock prices only, so a pile of
  sold-out loss-leaders cannot drag the "typical price" down.
"""

from __future__ import annotations

import statistics
from dataclasses import dataclass, field
from itertools import groupby

from .models import Offer, StockStatus

# Sort rank per status: in-stock first, unverified next, sold-out last.
_STOCK_RANK = {
    StockStatus.IN_STOCK: 0,
    StockStatus.UNKNOWN: 1,
    StockStatus.SOLD_OUT: 2,
}


def sort_offers(offers: list[Offer]) -> list[Offer]:
    """In-stock first (cheapest first), then unknown, sold-out last."""
    return sorted(
        offers,
        key=lambda o: (_STOCK_RANK[o.stock], o.price, o.merchant),
    )


@dataclass(frozen=True)
class ProductSummary:
    """Aggregated view of all offers for one product."""

    product: str
    offers: list[Offer] = field(default_factory=list)  # pre-sorted, sold-out last
    lowest_in_stock: Offer | None = None
    median_in_stock_price: float | None = None
    in_stock_count: int = 0
    unknown_count: int = 0
    sold_out_count: int = 0

    @property
    def total_count(self) -> int:
        return len(self.offers)

    def to_dict(self) -> dict:
        return {
            "product": self.product,
            "lowest_in_stock": (
                {
                    "merchant": self.lowest_in_stock.merchant,
                    "price": self.lowest_in_stock.price,
                    "url": self.lowest_in_stock.url,
                }
                if self.lowest_in_stock
                else None
            ),
            "median_in_stock_price": self.median_in_stock_price,
            "in_stock_count": self.in_stock_count,
            "unknown_count": self.unknown_count,
            "sold_out_count": self.sold_out_count,
            "total_count": self.total_count,
            "offers": [offer.to_dict() for offer in self.offers],
        }


def summarize_product(product: str, offers: list[Offer]) -> ProductSummary:
    ordered = sort_offers(offers)
    in_stock = [o for o in ordered if o.stock is StockStatus.IN_STOCK]
    return ProductSummary(
        product=product,
        offers=ordered,
        lowest_in_stock=min(in_stock, key=lambda o: o.price) if in_stock else None,
        median_in_stock_price=(
            float(statistics.median([o.price for o in in_stock])) if in_stock else None
        ),
        in_stock_count=len(in_stock),
        unknown_count=sum(1 for o in ordered if o.stock is StockStatus.UNKNOWN),
        sold_out_count=sum(1 for o in ordered if o.stock is StockStatus.SOLD_OUT),
    )


def summarize(offers: list[Offer]) -> list[ProductSummary]:
    """Group offers by product; summaries sorted by product name."""
    by_product = sorted(offers, key=lambda o: o.product)
    return [
        summarize_product(product, list(group))
        for product, group in groupby(by_product, key=lambda o: o.product)
    ]

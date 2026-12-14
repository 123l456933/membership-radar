"""Core data model: a single price offer from one merchant."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Mapping


class StockStatus(str, Enum):
    """Inventory status of an offer.

    ``UNKNOWN`` means the stock was not verified. Such offers are shown
    separately and never count towards the in-stock lowest price: an
    unverified low price is exactly how sold-out bait pricing hides.
    """

    IN_STOCK = "in_stock"
    SOLD_OUT = "sold_out"
    UNKNOWN = "unknown"

    @classmethod
    def parse(cls, value: Any) -> "StockStatus":
        if isinstance(value, cls):
            return value
        text = str(value).strip().lower()
        aliases = {
            "in_stock": cls.IN_STOCK,
            "in stock": cls.IN_STOCK,
            "available": cls.IN_STOCK,
            "有货": cls.IN_STOCK,
            "sold_out": cls.SOLD_OUT,
            "sold out": cls.SOLD_OUT,
            "out_of_stock": cls.SOLD_OUT,
            "out of stock": cls.SOLD_OUT,
            "售罄": cls.SOLD_OUT,
            "缺货": cls.SOLD_OUT,
            "unknown": cls.UNKNOWN,
            "unverified": cls.UNKNOWN,
            "未核实": cls.UNKNOWN,
            "未知": cls.UNKNOWN,
            "": cls.UNKNOWN,
        }
        if text in aliases:
            return aliases[text]
        raise ValueError(f"unknown stock status: {value!r}")


def parse_checked_at(value: Any) -> datetime | None:
    """Parse an ISO-8601 timestamp (``Z`` suffix supported) or return None."""
    if value is None or value == "":
        return None
    if isinstance(value, datetime):
        return value
    text = str(value).strip()
    if text.endswith(("Z", "z")):
        text = text[:-1] + "+00:00"
    parsed = datetime.fromisoformat(text)
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed


@dataclass(frozen=True)
class Offer:
    """One merchant's offer for one product.

    Attributes:
        product: Product name, e.g. ``"Example AI Plus (1 month)"``.
        merchant: Merchant / shop name.
        price: Price as a number (currency is the caller's convention;
            keep one currency per report).
        stock: Verified inventory status.
        url: Link to the listing (may be empty).
        checked_at: When the price/stock was last verified, if known.
    """

    product: str
    merchant: str
    price: float
    stock: StockStatus = StockStatus.UNKNOWN
    url: str = ""
    checked_at: datetime | None = None

    def __post_init__(self) -> None:
        if not str(self.product).strip():
            raise ValueError("product must not be empty")
        if not str(self.merchant).strip():
            raise ValueError("merchant must not be empty")
        price = float(self.price)
        if price < 0:
            raise ValueError(f"price must not be negative: {self.price!r}")
        # frozen dataclass: normalise types via object.__setattr__
        object.__setattr__(self, "price", price)
        object.__setattr__(self, "stock", StockStatus.parse(self.stock))
        object.__setattr__(self, "checked_at", parse_checked_at(self.checked_at))

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "Offer":
        """Build an Offer from a plain dict with the canonical field names."""
        return cls(
            product=str(data["product"]),
            merchant=str(data["merchant"]),
            price=float(data["price"]),
            stock=StockStatus.parse(data.get("stock", "unknown")),
            url=str(data.get("url", "") or ""),
            checked_at=parse_checked_at(data.get("checked_at")),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "product": self.product,
            "merchant": self.merchant,
            "price": self.price,
            "stock": self.stock.value,
            "url": self.url,
            "checked_at": self.checked_at.isoformat() if self.checked_at else None,
        }

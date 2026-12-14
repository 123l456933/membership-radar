"""Generic JSON API data source.

Fetches a URL with :mod:`urllib` (standard library only) and maps each
item in the response onto an :class:`Offer` using a field-mapping config,
so most price-listing APIs can be wired up without writing code::

    source = JsonApiSource(
        "https://example.com/api/prices",
        field_map={
            "product": "title",
            "merchant": "shop.name",      # dotted paths walk nested dicts
            "price": "amount",
            "stock": "inventory_state",
            "url": "link",
            "checked_at": "updated_at",
        },
        items_path="data.items",          # where the list lives (optional)
        stock_map={"on_sale": "in_stock", "gone": "sold_out"},
        defaults={"product": "Example AI Plus (1 month)"},
    )
    offers = source.fetch()

Only ``price`` and ``merchant`` are strictly required from the payload;
anything else can come from ``defaults``. Unmapped/missing stock values
become ``unknown`` — never silently treated as in stock.
"""

from __future__ import annotations

import json
import urllib.request
from typing import Any, Mapping

from ..models import Offer, StockStatus
from .base import DataSource

_OFFER_FIELDS = ("product", "merchant", "price", "stock", "url", "checked_at")


def _dig(data: Any, dotted_path: str) -> Any:
    """Walk ``a.b.c`` through nested dicts; return None if any hop misses."""
    current = data
    for part in dotted_path.split("."):
        if not isinstance(current, dict) or part not in current:
            return None
        current = current[part]
    return current


class JsonApiSource(DataSource):
    """Fetch offers from a JSON HTTP API via a field-mapping config."""

    def __init__(
        self,
        url: str,
        field_map: Mapping[str, str] | None = None,
        *,
        items_path: str | None = None,
        stock_map: Mapping[str, str] | None = None,
        defaults: Mapping[str, Any] | None = None,
        headers: Mapping[str, str] | None = None,
        timeout: float = 15.0,
    ) -> None:
        self.url = url
        self.name = f"json-api:{url}"
        # Default mapping = canonical field names.
        self.field_map: dict[str, str] = {f: f for f in _OFFER_FIELDS}
        if field_map:
            unknown = set(field_map) - set(_OFFER_FIELDS)
            if unknown:
                raise ValueError(f"unknown offer fields in field_map: {sorted(unknown)}")
            self.field_map.update(field_map)
        self.items_path = items_path
        self.stock_map = dict(stock_map or {})
        self.defaults = dict(defaults or {})
        self.headers = dict(headers or {})
        self.timeout = timeout

    # -- fetching ---------------------------------------------------------
    def _fetch_payload(self) -> Any:
        request = urllib.request.Request(
            self.url,
            headers={"Accept": "application/json", **self.headers},
        )
        with urllib.request.urlopen(request, timeout=self.timeout) as response:
            charset = response.headers.get_content_charset() or "utf-8"
            return json.loads(response.read().decode(charset))

    def fetch(self) -> list[Offer]:
        return self.offers_from_payload(self._fetch_payload())

    # -- mapping (separated so it is unit-testable without network) -------
    def offers_from_payload(self, payload: Any) -> list[Offer]:
        items = _dig(payload, self.items_path) if self.items_path else payload
        if isinstance(items, dict) and isinstance(items.get("offers"), list):
            items = items["offers"]
        if not isinstance(items, list):
            raise ValueError(
                "API payload does not contain a list of items"
                + (f" at {self.items_path!r}" if self.items_path else "")
            )
        return [self._map_item(item) for item in items]

    def _map_item(self, item: Any) -> Offer:
        if not isinstance(item, dict):
            raise ValueError(f"API item is not an object: {item!r}")
        values: dict[str, Any] = {}
        for field in _OFFER_FIELDS:
            raw = _dig(item, self.field_map[field])
            if raw is None:
                raw = self.defaults.get(field)
            values[field] = raw

        raw_stock = values.get("stock")
        if raw_stock is None:
            stock = StockStatus.UNKNOWN
        elif str(raw_stock) in self.stock_map:
            stock = StockStatus.parse(self.stock_map[str(raw_stock)])
        else:
            # Unrecognised stock strings degrade to UNKNOWN, not IN_STOCK:
            # an unverified offer must never win the lowest-price slot.
            try:
                stock = StockStatus.parse(raw_stock)
            except ValueError:
                stock = StockStatus.UNKNOWN

        if values.get("product") is None or values.get("merchant") is None:
            raise ValueError(
                "API item is missing product/merchant and no default was "
                f"configured: {item!r}"
            )
        if values.get("price") is None:
            raise ValueError(f"API item is missing a price: {item!r}")

        return Offer(
            product=str(values["product"]),
            merchant=str(values["merchant"]),
            price=float(values["price"]),
            stock=stock,
            url=str(values.get("url") or ""),
            checked_at=values.get("checked_at"),
        )

"""Local JSON file data source.

Accepted shapes:

1. A bare list of offer objects::

       [{"product": "...", "merchant": "...", "price": 9.9,
         "stock": "in_stock", "url": "https://...", "checked_at": "..."}]

2. An object wrapping the list under an ``"offers"`` key::

       {"offers": [ ... ]}
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from ..models import Offer
from .base import DataSource


def offers_from_payload(payload: Any) -> list[Offer]:
    """Convert a decoded JSON payload into offers (shared by sources)."""
    if isinstance(payload, dict):
        items = payload.get("offers")
        if items is None:
            raise ValueError('JSON object payload must contain an "offers" list')
    elif isinstance(payload, list):
        items = payload
    else:
        raise ValueError(f"unsupported JSON payload type: {type(payload).__name__}")
    if not isinstance(items, list):
        raise ValueError('"offers" must be a list')
    return [Offer.from_dict(item) for item in items]


class JsonFileSource(DataSource):
    """Read offers from a local JSON file."""

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        self.name = f"json-file:{self.path}"

    def fetch(self) -> list[Offer]:
        with self.path.open("r", encoding="utf-8") as fh:
            payload = json.load(fh)
        return offers_from_payload(payload)

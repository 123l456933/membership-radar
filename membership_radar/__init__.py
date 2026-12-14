"""membership-radar: honest low-price membership monitoring.

Only verified in-stock prices count towards the headline lowest price;
sold-out offers sink to the bottom and unverified stock is labelled
separately. Standard library only, Python 3.10+.
"""

from .aggregate import ProductSummary, sort_offers, summarize, summarize_product
from .models import Offer, StockStatus
from .report import render_json, render_markdown
from .sources import DataSource, JsonApiSource, JsonFileSource

__version__ = "0.1.0"

__all__ = [
    "DataSource",
    "JsonApiSource",
    "JsonFileSource",
    "Offer",
    "ProductSummary",
    "StockStatus",
    "__version__",
    "render_json",
    "render_markdown",
    "sort_offers",
    "summarize",
    "summarize_product",
]

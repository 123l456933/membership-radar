"""Data-source adapter interface.

A data source is anything that can ``fetch()`` a list of :class:`Offer`.
Implement :class:`DataSource` (or just provide a ``fetch`` method — the
aggregation layer only relies on that one method) to plug in a new
marketplace, spreadsheet, API, scraper, etc.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from ..models import Offer


class DataSource(ABC):
    """Base class for pluggable offer data sources."""

    #: Human-readable source name, used in reports/logs.
    name: str = "unnamed-source"

    @abstractmethod
    def fetch(self) -> list[Offer]:
        """Return the current offers from this source."""
        raise NotImplementedError

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class RateHelper(ABC):
    """Base helper carrying quote and pillar metadata."""

    quote: float
    earliest_date: date
    latest_date: date
    pillar_date: date

    @abstractmethod
    def implied_quote(self, curve: object) -> float:
        """Return quote implied by the supplied curve."""

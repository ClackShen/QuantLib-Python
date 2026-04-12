from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class CashFlow(ABC):
    """Base cashflow paid on a given payment date."""

    payment_date: date

    @abstractmethod
    def amount(self, **kwargs: object) -> float:
        """Return the cash amount paid at ``payment_date``."""

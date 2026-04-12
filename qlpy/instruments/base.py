from __future__ import annotations

from abc import ABC, abstractmethod


class Instrument(ABC):
    """Base instrument interface for deterministic pricing."""

    @abstractmethod
    def npv(self, discount_curve: object, forward_curve: object | None = None) -> float:
        """Return net present value under the supplied curves."""

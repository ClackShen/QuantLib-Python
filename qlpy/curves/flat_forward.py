from __future__ import annotations

from datetime import date

from qlpy.curves.base import YieldTermStructure, discount_factor_from_zero_rate
from qlpy.time import Compounding, Frequency


class FlatForward(YieldTermStructure):
    """Flat zero-rate term structure anchored at a reference date."""

    def __init__(
        self,
        reference_date: date,
        forward_rate: float,
        day_count: object,
        compounding: str | Compounding | None = None,
        frequency: Frequency | None = None,
    ) -> None:
        super().__init__(reference_date=reference_date, day_count=day_count)
        self.forward_rate_value = forward_rate
        self.compounding = compounding or Compounding.CONTINUOUS
        self.frequency = frequency

    def discount(self, target_date: date) -> float:
        """Return the flat-curve discount factor at the target date."""

        time = self.time_from_reference(target_date)
        if time <= 0.0:
            return 1.0
        return discount_factor_from_zero_rate(
            self.forward_rate_value,
            time,
            compounding=self.compounding,
            frequency=self.frequency,
        )
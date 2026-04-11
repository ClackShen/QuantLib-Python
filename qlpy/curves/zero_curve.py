from __future__ import annotations

from datetime import date
from typing import Sequence

from qlpy.curves.base import InterpolatedDiscountCurve, discount_factor_from_zero_rate
from qlpy.time import Compounding, Frequency


class ZeroCurve(InterpolatedDiscountCurve):
    """Direct curve built from pillar zero-rate quotes."""

    def __init__(
        self,
        reference_date: date,
        dates: Sequence[date],
        zero_rates: Sequence[float],
        day_count: object,
        compounding: str | Compounding | None = None,
        frequency: Frequency | None = None,
        interpolation_objective: str = "zero_rate",
        interpolation_method: str = "linear",
    ) -> None:
        times = [day_count.year_fraction(reference_date, pillar_date) for pillar_date in dates]
        discount_factors = [
            discount_factor_from_zero_rate(
                zero_rate,
                time,
                compounding=compounding,
                frequency=frequency,
            )
            for zero_rate, time in zip(zero_rates, times)
        ]
        super().__init__(
            reference_date=reference_date,
            dates=dates,
            discount_factors=discount_factors,
            day_count=day_count,
            interpolation_objective=interpolation_objective,
            interpolation_method=interpolation_method,
        )
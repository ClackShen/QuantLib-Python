from __future__ import annotations

from datetime import date
from typing import Sequence

from qlpy.curves.base import InterpolatedDiscountCurve


class DiscountCurve(InterpolatedDiscountCurve):
    """Direct curve built from pillar discount factors."""

    def __init__(
        self,
        reference_date: date,
        dates: Sequence[date],
        discount_factors: Sequence[float],
        day_count: object,
        interpolation_objective: str = "zero_rate",
        interpolation_method: str = "linear",
    ) -> None:
        super().__init__(
            reference_date=reference_date,
            dates=dates,
            discount_factors=discount_factors,
            day_count=day_count,
            interpolation_objective=interpolation_objective,
            interpolation_method=interpolation_method,
        )
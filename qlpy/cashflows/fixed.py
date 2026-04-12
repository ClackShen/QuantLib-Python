from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from qlpy.cashflows.base import CashFlow


@dataclass(frozen=True)
class FixedRateCoupon(CashFlow):
    """Fixed coupon with pre-defined rate and accrual period."""

    accrual_start: date
    accrual_end: date
    notional: float
    fixed_rate: float
    day_count: object

    @property
    def accrual_factor(self) -> float:
        """Return the accrual factor over the coupon period."""

        return self.day_count.year_fraction(self.accrual_start, self.accrual_end)

    def amount(self, **kwargs: object) -> float:
        """Return the coupon amount."""

        return self.notional * self.fixed_rate * self.accrual_factor

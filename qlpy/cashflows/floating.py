from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from qlpy.cashflows.base import CashFlow


_SUPPORTED_PROJECTION_MODES = {"forward_curve", "index_fixing"}


@dataclass(frozen=True)
class IborCoupon(CashFlow):
    """Ibor-indexed coupon with optional spread and in-arrears fixing."""

    accrual_start: date
    accrual_end: date
    notional: float
    index: object
    spread: float = 0.0
    in_arrears: bool = False

    @property
    def fixing_date(self) -> date:
        """Return the fixing date used for this coupon."""

        if self.in_arrears:
            return self.index.fixing_date(self.accrual_end)
        return self.index.fixing_date(self.accrual_start)

    @property
    def accrual_factor(self) -> float:
        """Return the accrual factor over the coupon period."""

        return self.index.day_count.year_fraction(self.accrual_start, self.accrual_end)

    def forecast_rate(self, forward_curve: object | None = None, projection_mode: str = "forward_curve") -> float:
        """Return the projected floating rate for the coupon period."""

        curve = forward_curve or self.index.yield_curve
        if curve is None:
            raise ValueError(f"Cannot forecast floating coupon for {self.index.name} without a yield curve")

        if forward_curve is None:
            return self.index.forecast_fixing(self.fixing_date)

        if projection_mode not in _SUPPORTED_PROJECTION_MODES:
            raise ValueError(f"Unsupported projection mode: {projection_mode}")

        if projection_mode == "forward_curve":
            accrual = self.index.day_count.year_fraction(self.accrual_start, self.accrual_end)
            if accrual <= 0.0:
                raise ValueError("Floating coupon forecast requires positive accrual")
            return (curve.discount(self.accrual_start) / curve.discount(self.accrual_end) - 1.0) / accrual

        value_date = self.index.value_date(self.fixing_date)
        maturity_date = self.index.maturity_date(value_date)
        accrual = self.index.day_count.year_fraction(value_date, maturity_date)
        if accrual <= 0.0:
            raise ValueError("Floating coupon forecast requires positive accrual")
        return (curve.discount(value_date) / curve.discount(maturity_date) - 1.0) / accrual

    def amount(self, **kwargs: object) -> float:
        """Return the coupon amount using forecast rate plus spread."""

        forward_curve = kwargs.get("forward_curve")
        projection_mode = kwargs.get("projection_mode", "forward_curve")
        rate = self.forecast_rate(forward_curve=forward_curve, projection_mode=projection_mode)
        return self.notional * (rate + self.spread) * self.accrual_factor

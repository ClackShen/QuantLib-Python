from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class FixedLeg:
    """Collection of fixed-rate coupons."""

    coupons: list[object]

    def annuity(self, discount_curve: object) -> float:
        """Return notional-weighted discounted accrual sum."""

        return sum(
            coupon.notional * coupon.accrual_factor * discount_curve.discount(coupon.payment_date)
            for coupon in self.coupons
        )

    def npv(self, discount_curve: object) -> float:
        """Return discounted present value of fixed coupons."""

        return sum(coupon.amount() * discount_curve.discount(coupon.payment_date) for coupon in self.coupons)


@dataclass(frozen=True)
class IborLeg:
    """Collection of ibor coupons."""

    coupons: list[object]

    def spread_sensitivity(self, discount_curve: object) -> float:
        """Return dNPV/dSpread for the leg."""

        return sum(
            coupon.notional * coupon.accrual_factor * discount_curve.discount(coupon.payment_date)
            for coupon in self.coupons
        )

    def npv(
        self,
        discount_curve: object,
        forward_curve: object | None = None,
        projection_mode: str = "forward_curve",
    ) -> float:
        """Return discounted present value of floating coupons."""

        return sum(
            coupon.amount(forward_curve=forward_curve, projection_mode=projection_mode)
            * discount_curve.discount(coupon.payment_date)
            for coupon in self.coupons
        )

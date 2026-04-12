from __future__ import annotations

from dataclasses import dataclass

from qlpy.cashflows.fixed import FixedRateCoupon
from qlpy.cashflows.floating import IborCoupon
from qlpy.cashflows.legs import FixedLeg, IborLeg
from qlpy.instruments.base import Instrument
from qlpy.time import BusinessDayConvention, DateGenerationRule, Schedule


@dataclass
class VanillaSwap(Instrument):
    """Vanilla fixed-vs-ibor interest-rate swap."""

    start_date: object
    maturity_date: object
    notional: float
    fixed_rate: float
    fixed_leg_tenor: object
    fixed_day_count: object
    float_index: object
    spread: float = 0.0
    pay_fixed: bool = True
    in_arrears: bool = False
    fixed_leg_convention: BusinessDayConvention = BusinessDayConvention.MODIFIED_FOLLOWING
    float_leg_convention: BusinessDayConvention = BusinessDayConvention.MODIFIED_FOLLOWING

    def _build_fixed_leg(self) -> FixedLeg:
        schedule = Schedule(
            effective_date=self.start_date,
            termination_date=self.maturity_date,
            tenor=self.fixed_leg_tenor,
            calendar=self.float_index.maturity_calendar,
            convention=self.fixed_leg_convention,
            termination_convention=self.fixed_leg_convention,
            rule=DateGenerationRule.FORWARD,
            end_of_month=self.float_index.end_of_month,
        )
        dates = schedule.dates()
        coupons = [
            FixedRateCoupon(
                payment_date=end_date,
                accrual_start=start_date,
                accrual_end=end_date,
                notional=self.notional,
                fixed_rate=self.fixed_rate,
                day_count=self.fixed_day_count,
            )
            for start_date, end_date in zip(dates[:-1], dates[1:])
        ]
        return FixedLeg(coupons=coupons)

    def _build_floating_leg(self) -> IborLeg:
        schedule = Schedule(
            effective_date=self.start_date,
            termination_date=self.maturity_date,
            tenor=self.float_index.tenor,
            calendar=self.float_index.maturity_calendar,
            convention=self.float_leg_convention,
            termination_convention=self.float_leg_convention,
            rule=DateGenerationRule.FORWARD,
            end_of_month=self.float_index.end_of_month,
        )
        dates = schedule.dates()
        coupons = [
            IborCoupon(
                payment_date=end_date,
                accrual_start=start_date,
                accrual_end=end_date,
                notional=self.notional,
                index=self.float_index,
                spread=self.spread,
                in_arrears=self.in_arrears,
            )
            for start_date, end_date in zip(dates[:-1], dates[1:])
        ]
        return IborLeg(coupons=coupons)

    def fixed_leg_npv(self, discount_curve: object) -> float:
        """Return the fixed-leg discounted present value."""

        return self._build_fixed_leg().npv(discount_curve=discount_curve)

    def floating_leg_npv(
        self,
        discount_curve: object,
        forward_curve: object | None = None,
        projection_mode: str = "forward_curve",
    ) -> float:
        """Return the floating-leg discounted present value."""

        return self._build_floating_leg().npv(
            discount_curve=discount_curve,
            forward_curve=forward_curve,
            projection_mode=projection_mode,
        )

    def fixed_leg_bps(self, discount_curve: object) -> float:
        """Return the fixed-leg basis point value for quoted coupon rate shifts."""

        return self._build_fixed_leg().annuity(discount_curve=discount_curve) * 1e-4

    def npv(
        self,
        discount_curve: object,
        forward_curve: object | None = None,
        projection_mode: str = "forward_curve",
    ) -> float:
        """Return payer/receiver swap NPV from fixed and floating legs."""

        fixed_npv = self.fixed_leg_npv(discount_curve=discount_curve)
        floating_npv = self.floating_leg_npv(
            discount_curve=discount_curve,
            forward_curve=forward_curve,
            projection_mode=projection_mode,
        )
        if self.pay_fixed:
            return floating_npv - fixed_npv
        return fixed_npv - floating_npv

    def fair_rate(
        self,
        discount_curve: object,
        forward_curve: object | None = None,
        projection_mode: str = "forward_curve",
    ) -> float:
        """Return the fixed coupon rate that reprices the swap to zero NPV."""

        fixed_leg = self._build_fixed_leg()
        annuity = fixed_leg.annuity(discount_curve=discount_curve)
        if annuity <= 0.0:
            raise ValueError("Cannot compute fair rate with non-positive fixed-leg annuity")

        floating_npv = self.floating_leg_npv(
            discount_curve=discount_curve,
            forward_curve=forward_curve,
            projection_mode=projection_mode,
        )
        return floating_npv / annuity

    def fair_spread(
        self,
        discount_curve: object,
        forward_curve: object | None = None,
        projection_mode: str = "forward_curve",
    ) -> float:
        """Return floating spread that reprices the swap to zero NPV."""

        floating_leg = self._build_floating_leg()
        spread_sensitivity = floating_leg.spread_sensitivity(discount_curve=discount_curve)
        if spread_sensitivity <= 0.0:
            raise ValueError("Cannot compute fair spread with non-positive floating-leg spread sensitivity")

        no_spread_swap = VanillaSwap(
            start_date=self.start_date,
            maturity_date=self.maturity_date,
            notional=self.notional,
            fixed_rate=self.fixed_rate,
            fixed_leg_tenor=self.fixed_leg_tenor,
            fixed_day_count=self.fixed_day_count,
            float_index=self.float_index,
            spread=0.0,
            pay_fixed=self.pay_fixed,
            in_arrears=self.in_arrears,
            fixed_leg_convention=self.fixed_leg_convention,
            float_leg_convention=self.float_leg_convention,
        )

        fixed_npv = no_spread_swap.fixed_leg_npv(discount_curve=discount_curve)
        floating_no_spread_npv = no_spread_swap.floating_leg_npv(
            discount_curve=discount_curve,
            forward_curve=forward_curve,
            projection_mode=projection_mode,
        )
        return (fixed_npv - floating_no_spread_npv) / spread_sensitivity

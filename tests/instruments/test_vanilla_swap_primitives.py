from datetime import date

import pytest
from dateutil.relativedelta import relativedelta

from qlpy.curves.discount_curve import DiscountCurve
from qlpy.curves.flat_forward import FlatForward
from qlpy.cashflows.floating import IborCoupon
from qlpy.indexes.ibor import IborIndex
from qlpy.time import Actual360, Thirty360, Calendar


@pytest.fixture
def upward_curve() -> DiscountCurve:
    reference_date = date(2024, 1, 2)
    dates = [date(2025, 1, 2), date(2027, 1, 2), date(2029, 1, 2)]
    discounts = [0.9800, 0.9300, 0.8600]
    return DiscountCurve(
        reference_date=reference_date,
        dates=dates,
        discount_factors=discounts,
        day_count=Actual360(),
    )


@pytest.fixture
def euribor_6m(upward_curve: DiscountCurve) -> IborIndex:
    return IborIndex(
        family_name="Euribor",
        tenor=relativedelta(months=6),
        fixing_days=2,
        fixing_calendar=Calendar.target(),
        day_count=Actual360(),
        yield_curve=upward_curve,
    )


def test_fair_rate_reprices_swap_to_zero_npv(euribor_6m: IborIndex, upward_curve: DiscountCurve) -> None:
    from qlpy.instruments.swap import VanillaSwap

    start_date = date(2024, 1, 4)
    maturity_date = date(2029, 1, 4)
    template = VanillaSwap(
        start_date=start_date,
        maturity_date=maturity_date,
        notional=1_000_000.0,
        fixed_rate=0.01,
        fixed_leg_tenor=relativedelta(months=12),
        fixed_day_count=Thirty360("BondBasis"),
        float_index=euribor_6m,
        spread=0.0,
        pay_fixed=True,
    )

    fair_rate = template.fair_rate(discount_curve=upward_curve)
    par_swap = VanillaSwap(
        start_date=start_date,
        maturity_date=maturity_date,
        notional=1_000_000.0,
        fixed_rate=fair_rate,
        fixed_leg_tenor=relativedelta(months=12),
        fixed_day_count=Thirty360("BondBasis"),
        float_index=euribor_6m,
        spread=0.0,
        pay_fixed=True,
    )

    assert par_swap.npv(discount_curve=upward_curve) == pytest.approx(0.0, abs=1e-8, rel=1e-9)


def test_fair_spread_reprices_swap_to_zero_npv(euribor_6m: IborIndex, upward_curve: DiscountCurve) -> None:
    from qlpy.instruments.swap import VanillaSwap

    start_date = date(2024, 1, 4)
    maturity_date = date(2029, 1, 4)
    template = VanillaSwap(
        start_date=start_date,
        maturity_date=maturity_date,
        notional=1_000_000.0,
        fixed_rate=0.028,
        fixed_leg_tenor=relativedelta(months=12),
        fixed_day_count=Thirty360("BondBasis"),
        float_index=euribor_6m,
        spread=-0.002,
        pay_fixed=True,
    )

    fair_spread = template.fair_spread(discount_curve=upward_curve)
    par_swap = VanillaSwap(
        start_date=start_date,
        maturity_date=maturity_date,
        notional=1_000_000.0,
        fixed_rate=0.028,
        fixed_leg_tenor=relativedelta(months=12),
        fixed_day_count=Thirty360("BondBasis"),
        float_index=euribor_6m,
        spread=fair_spread,
        pay_fixed=True,
    )

    assert par_swap.npv(discount_curve=upward_curve) == pytest.approx(0.0, abs=1e-8, rel=1e-9)


def test_swap_npv_decreases_when_fixed_rate_increases(euribor_6m: IborIndex, upward_curve: DiscountCurve) -> None:
    from qlpy.instruments.swap import VanillaSwap

    start_date = date(2024, 1, 4)
    maturity_date = date(2029, 1, 4)
    low_coupon = VanillaSwap(
        start_date=start_date,
        maturity_date=maturity_date,
        notional=1_000_000.0,
        fixed_rate=0.01,
        fixed_leg_tenor=relativedelta(months=12),
        fixed_day_count=Thirty360("BondBasis"),
        float_index=euribor_6m,
        spread=0.0,
        pay_fixed=True,
    )
    high_coupon = VanillaSwap(
        start_date=start_date,
        maturity_date=maturity_date,
        notional=1_000_000.0,
        fixed_rate=0.04,
        fixed_leg_tenor=relativedelta(months=12),
        fixed_day_count=Thirty360("BondBasis"),
        float_index=euribor_6m,
        spread=0.0,
        pay_fixed=True,
    )

    assert high_coupon.npv(discount_curve=upward_curve) < low_coupon.npv(discount_curve=upward_curve)


def test_swap_npv_increases_when_floating_spread_increases(euribor_6m: IborIndex, upward_curve: DiscountCurve) -> None:
    from qlpy.instruments.swap import VanillaSwap

    start_date = date(2024, 1, 4)
    maturity_date = date(2029, 1, 4)
    low_spread = VanillaSwap(
        start_date=start_date,
        maturity_date=maturity_date,
        notional=1_000_000.0,
        fixed_rate=0.025,
        fixed_leg_tenor=relativedelta(months=12),
        fixed_day_count=Thirty360("BondBasis"),
        float_index=euribor_6m,
        spread=0.0,
        pay_fixed=True,
    )
    high_spread = VanillaSwap(
        start_date=start_date,
        maturity_date=maturity_date,
        notional=1_000_000.0,
        fixed_rate=0.025,
        fixed_leg_tenor=relativedelta(months=12),
        fixed_day_count=Thirty360("BondBasis"),
        float_index=euribor_6m,
        spread=0.002,
        pay_fixed=True,
    )

    assert high_spread.npv(discount_curve=upward_curve) > low_spread.npv(discount_curve=upward_curve)


def test_in_arrears_changes_floating_leg_value(euribor_6m: IborIndex, upward_curve: DiscountCurve) -> None:
    from qlpy.instruments.swap import VanillaSwap

    start_date = date(2024, 1, 4)
    maturity_date = date(2028, 1, 4)
    standard = VanillaSwap(
        start_date=start_date,
        maturity_date=maturity_date,
        notional=1_000_000.0,
        fixed_rate=0.025,
        fixed_leg_tenor=relativedelta(months=12),
        fixed_day_count=Thirty360("BondBasis"),
        float_index=euribor_6m,
        spread=0.0,
        pay_fixed=True,
        in_arrears=False,
    )
    in_arrears = VanillaSwap(
        start_date=start_date,
        maturity_date=maturity_date,
        notional=1_000_000.0,
        fixed_rate=0.025,
        fixed_leg_tenor=relativedelta(months=12),
        fixed_day_count=Thirty360("BondBasis"),
        float_index=euribor_6m,
        spread=0.0,
        pay_fixed=True,
        in_arrears=True,
    )

    assert in_arrears.npv(discount_curve=upward_curve) != pytest.approx(standard.npv(discount_curve=upward_curve), abs=1e-8, rel=1e-9)


def test_forward_curve_projection_defaults_to_coupon_period_and_mode_is_selectable() -> None:
    reference_date = date(2024, 1, 2)
    projection_curve = FlatForward(
        reference_date=reference_date,
        forward_rate=0.035,
        day_count=Actual360(),
    )
    index_curve = FlatForward(
        reference_date=reference_date,
        forward_rate=0.02,
        day_count=Actual360(),
    )
    index = IborIndex(
        family_name="Euribor",
        tenor=relativedelta(months=6),
        fixing_days=2,
        fixing_calendar=Calendar.target(),
        day_count=Actual360(),
        yield_curve=index_curve,
    )

    coupon = IborCoupon(
        payment_date=date(2024, 10, 4),
        accrual_start=date(2024, 4, 4),
        accrual_end=date(2024, 10, 4),
        notional=1.0,
        index=index,
        in_arrears=True,
    )

    accrual = index.day_count.year_fraction(coupon.accrual_start, coupon.accrual_end)
    expected_coupon_period = (
        projection_curve.discount(coupon.accrual_start) / projection_curve.discount(coupon.accrual_end) - 1.0
    ) / accrual

    default_rate = coupon.forecast_rate(forward_curve=projection_curve)
    coupon_period_rate = coupon.forecast_rate(forward_curve=projection_curve, projection_mode="forward_curve")
    index_fixing_rate = coupon.forecast_rate(forward_curve=projection_curve, projection_mode="index_fixing")

    assert default_rate == pytest.approx(expected_coupon_period, abs=1e-12, rel=1e-12)
    assert coupon_period_rate == pytest.approx(default_rate, abs=1e-12, rel=1e-12)
    assert index_fixing_rate != pytest.approx(default_rate, abs=1e-12, rel=1e-12)


def test_floating_coupon_rejects_unsupported_projection_mode(euribor_6m: IborIndex) -> None:
    coupon = IborCoupon(
        payment_date=date(2024, 7, 4),
        accrual_start=date(2024, 1, 4),
        accrual_end=date(2024, 7, 4),
        notional=1.0,
        index=euribor_6m,
    )

    with pytest.raises(ValueError, match="Unsupported projection mode: unknown"):
        coupon.forecast_rate(forward_curve=euribor_6m.yield_curve, projection_mode="unknown")

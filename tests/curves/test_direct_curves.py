from datetime import date
from math import exp, log

import pytest

from qlpy.time import Actual360, Actual365Fixed, Frequency


def test_flat_forward_discount_zero_and_forward_are_consistent() -> None:
    from qlpy.curves.flat_forward import FlatForward

    reference_date = date(2024, 1, 2)
    curve = FlatForward(
        reference_date=reference_date,
        forward_rate=0.05,
        day_count=Actual365Fixed(),
    )

    six_months = date(2024, 7, 2)
    one_year = date(2025, 1, 2)
    forward_accrual = Actual365Fixed().year_fraction(six_months, one_year)

    expected_discount = exp(-0.05 * (182.0 / 365.0))
    assert curve.discount(six_months) == pytest.approx(expected_discount)
    assert curve.zero_rate(one_year) == pytest.approx(0.05)
    assert curve.forward_rate(six_months, one_year, compounding="continuous") == pytest.approx(0.05, abs=1e-12)
    assert curve.forward_rate(six_months, one_year) == pytest.approx((exp(0.05 * forward_accrual) - 1.0) / forward_accrual)


def test_discount_curve_interpolates_on_zero_rates_using_linear_rule() -> None:
    from qlpy.curves.discount_curve import DiscountCurve

    reference_date = date(2024, 1, 1)
    first_pillar = date(2025, 1, 1)
    second_pillar = date(2026, 1, 1)
    target_date = date(2025, 7, 1)
    day_count = Actual365Fixed()

    zero_rate_1 = 0.02
    zero_rate_2 = 0.03
    discount_1 = exp(-zero_rate_1 * day_count.year_fraction(reference_date, first_pillar))
    discount_2 = exp(-zero_rate_2 * day_count.year_fraction(reference_date, second_pillar))

    curve = DiscountCurve(
        reference_date=reference_date,
        dates=[first_pillar, second_pillar],
        discount_factors=[discount_1, discount_2],
        day_count=day_count,
    )

    target_time = day_count.year_fraction(reference_date, target_date)
    first_time = day_count.year_fraction(reference_date, first_pillar)
    second_time = day_count.year_fraction(reference_date, second_pillar)
    weight = (target_time - first_time) / (second_time - first_time)
    expected_zero = zero_rate_1 + weight * (zero_rate_2 - zero_rate_1)
    expected_discount = exp(-expected_zero * target_time)

    assert curve.zero_rate(target_date) == pytest.approx(expected_zero)
    assert curve.discount(target_date) == pytest.approx(expected_discount)


def test_zero_curve_shares_centralized_discount_conversion_with_discount_curve() -> None:
    from qlpy.curves.discount_curve import DiscountCurve
    from qlpy.curves.zero_curve import ZeroCurve

    reference_date = date(2024, 1, 1)
    pillar_dates = [date(2025, 1, 1), date(2026, 1, 1)]
    zero_rates = [0.02, 0.03]
    day_count = Actual365Fixed()

    zero_curve = ZeroCurve(
        reference_date=reference_date,
        dates=pillar_dates,
        zero_rates=zero_rates,
        day_count=day_count,
    )
    discount_curve = DiscountCurve(
        reference_date=reference_date,
        dates=pillar_dates,
        discount_factors=[zero_curve.discount(pillar_date) for pillar_date in pillar_dates],
        day_count=day_count,
    )

    target_date = date(2025, 9, 1)
    assert zero_curve.discount(target_date) == pytest.approx(discount_curve.discount(target_date))
    assert zero_curve.zero_rate(target_date) == pytest.approx(discount_curve.zero_rate(target_date))


def test_direct_curve_defaults_to_supported_interpolation_pair() -> None:
    from qlpy.curves.discount_curve import DiscountCurve

    curve = DiscountCurve(
        reference_date=date(2024, 1, 1),
        dates=[date(2025, 1, 1)],
        discount_factors=[0.99],
        day_count=Actual365Fixed(),
    )

    assert curve.interpolation_objective == "zero_rate"
    assert curve.interpolation_method == "linear"


def test_direct_curve_accepts_explicit_supported_interpolation_pair() -> None:
    from qlpy.curves.zero_curve import ZeroCurve

    day_count = Actual365Fixed()
    reference_date = date(2024, 1, 1)
    pillar_date = date(2025, 1, 1)
    curve = ZeroCurve(
        reference_date=reference_date,
        dates=[pillar_date],
        zero_rates=[0.02],
        day_count=day_count,
        interpolation_objective="zero_rate",
        interpolation_method="linear",
    )

    expected_discount = exp(-0.02 * day_count.year_fraction(reference_date, pillar_date))
    assert curve.discount(pillar_date) == pytest.approx(expected_discount)


def test_direct_curve_rejects_unsupported_interpolation_objective() -> None:
    from qlpy.curves.discount_curve import DiscountCurve

    with pytest.raises(ValueError, match="Unsupported interpolation objective: spline"):
        DiscountCurve(
            reference_date=date(2024, 1, 1),
            dates=[date(2025, 1, 1)],
            discount_factors=[0.99],
            day_count=Actual365Fixed(),
            interpolation_objective="spline",
        )


def test_direct_curve_rejects_unsupported_interpolation_method() -> None:
    from qlpy.curves.discount_curve import DiscountCurve

    with pytest.raises(ValueError, match="Unsupported interpolation method: cubic"):
        DiscountCurve(
            reference_date=date(2024, 1, 1),
            dates=[date(2025, 1, 1)],
            discount_factors=[0.99],
            day_count=Actual365Fixed(),
            interpolation_method="cubic",
        )


def test_direct_curve_rejects_unsupported_interpolation_pair() -> None:
    from qlpy.curves.zero_curve import ZeroCurve

    with pytest.raises(
        ValueError,
        match=r"Unsupported interpolation pair: objective='discount_factor', method='linear'",
    ):
        ZeroCurve(
            reference_date=date(2024, 1, 1),
            dates=[date(2025, 1, 1)],
            zero_rates=[0.02],
            day_count=Actual365Fixed(),
            interpolation_objective="discount_factor",
            interpolation_method="linear",
        )


def test_zero_curve_converts_compounded_zero_quotes_to_discounts() -> None:
    from qlpy.curves.zero_curve import ZeroCurve

    day_count = Actual365Fixed()
    reference_date = date(2024, 1, 1)
    pillar_date = date(2025, 1, 1)
    time = day_count.year_fraction(reference_date, pillar_date)
    curve = ZeroCurve(
        reference_date=reference_date,
        dates=[pillar_date],
        zero_rates=[0.04],
        day_count=day_count,
        compounding="compounded",
        frequency=Frequency.SEMIANNUAL,
    )

    expected_discount = 1.0 / (1.0 + 0.04 / 2.0) ** (2 * time)
    assert curve.discount(pillar_date) == pytest.approx(expected_discount)
    assert curve.zero_rate(pillar_date, compounding="continuous") == pytest.approx(-log(expected_discount) / time)


def test_discount_curve_forward_rate_matches_index_forecast_formula() -> None:
    from qlpy.curves.discount_curve import DiscountCurve

    reference_date = date(2024, 1, 1)
    start_date = date(2024, 7, 1)
    end_date = date(2024, 10, 1)
    day_count = Actual360()
    curve = DiscountCurve(
        reference_date=reference_date,
        dates=[start_date, end_date],
        discount_factors=[0.99, 0.98],
        day_count=day_count,
    )

    expected_forward = (curve.discount(start_date) / curve.discount(end_date) - 1.0) / day_count.year_fraction(start_date, end_date)
    assert curve.forward_rate(start_date, end_date) == pytest.approx(expected_forward)
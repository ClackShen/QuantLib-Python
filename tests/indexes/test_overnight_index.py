from datetime import date

import pytest

from qlpy.time import Actual360, Calendar, USMarket


@pytest.fixture(autouse=True)
def clear_fixing_histories() -> None:
    from qlpy.indexes.base import InterestRateIndex

    InterestRateIndex.clear_histories()


def test_rate_when_today_is_holiday_uses_last_available_fixing_then_forecast() -> None:
    from qlpy.curves.flat_forward import FlatForward
    from qlpy.indexes.overnight import OvernightIndex

    evaluation_date = date(2021, 11, 20)
    forecast_curve = FlatForward(
        reference_date=evaluation_date,
        forward_rate=0.0010,
        day_count=Actual360(),
    )
    sofr = OvernightIndex(
        name="SOFR",
        fixing_calendar=Calendar.unitedstates(USMarket.SETTLEMENT),
        day_count=Actual360(),
        yield_curve=forecast_curve,
    )

    historical_fixings = {
        date(2021, 11, 10): 0.0008,
        date(2021, 11, 12): 0.0007,
        date(2021, 11, 15): 0.0008,
        date(2021, 11, 16): 0.0008,
        date(2021, 11, 17): 0.0007,
        date(2021, 11, 18): 0.0009,
        date(2021, 11, 19): 0.0010,
    }
    for fixing_date, fixing in historical_fixings.items():
        sofr.add_fixing(fixing_date, fixing)

    rate = sofr.compounded_rate(
        start_date=date(2021, 11, 10),
        end_date=date(2021, 12, 10),
        evaluation_date=evaluation_date,
    )

    assert rate == pytest.approx(0.000930035180, abs=1e-12)


def test_overnight_forecast_fixing_matches_discount_ratio_formula() -> None:
    from qlpy.curves.flat_forward import FlatForward
    from qlpy.indexes.overnight import OvernightIndex

    reference_date = date(2024, 1, 2)
    curve = FlatForward(
        reference_date=reference_date,
        forward_rate=0.025,
        day_count=Actual360(),
    )
    index = OvernightIndex(
        name="SOFR",
        fixing_calendar=Calendar.unitedstates(USMarket.SETTLEMENT),
        day_count=Actual360(),
        yield_curve=curve,
    )

    fixing_date = date(2024, 1, 3)
    start_date = index.value_date(fixing_date)
    end_date = index.maturity_date(fixing_date)
    accrual = Actual360().year_fraction(start_date, end_date)
    expected = (curve.discount(start_date) / curve.discount(end_date) - 1.0) / accrual

    assert index.forecast_fixing(fixing_date) == pytest.approx(expected)


def test_compounded_rate_uses_same_day_historical_fixing_when_available() -> None:
    from qlpy.curves.flat_forward import FlatForward
    from qlpy.indexes.overnight import OvernightIndex

    evaluation_date = date(2021, 11, 23)
    curve = FlatForward(
        reference_date=evaluation_date,
        forward_rate=0.05,
        day_count=Actual360(),
    )
    index = OvernightIndex(
        name="SOFR",
        fixing_calendar=Calendar.unitedstates(USMarket.SETTLEMENT),
        day_count=Actual360(),
        yield_curve=curve,
    )
    index.add_fixing(evaluation_date, 0.0007)

    rate = index.compounded_rate(
        start_date=evaluation_date,
        end_date=date(2021, 11, 24),
        evaluation_date=evaluation_date,
    )

    assert rate == pytest.approx(0.0007, abs=1e-12)
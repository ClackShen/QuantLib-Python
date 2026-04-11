from datetime import date

import pytest
from dateutil.relativedelta import relativedelta

from qlpy.time import Actual360, Actual365Fixed, BusinessDayConvention, Calendar


@pytest.fixture(autouse=True)
def clear_fixing_histories() -> None:
    from qlpy.indexes.base import InterestRateIndex

    InterestRateIndex.clear_histories()


def test_fixing_history_is_shared_by_index_name() -> None:
    from qlpy.indexes.ibor import IborIndex

    calendar = Calendar.target()
    euribor_3m = IborIndex(
        family_name="Euribor",
        tenor=relativedelta(months=3),
        fixing_days=2,
        fixing_calendar=calendar,
        day_count=Actual360(),
    )
    euribor_6m = IborIndex(
        family_name="Euribor",
        tenor=relativedelta(months=6),
        fixing_days=2,
        fixing_calendar=calendar,
        day_count=Actual360(),
    )
    euribor_6m_clone = IborIndex(
        family_name="Euribor",
        tenor=relativedelta(months=6),
        fixing_days=2,
        fixing_calendar=calendar,
        day_count=Actual360(),
    )

    fixing_date = date(2024, 1, 3)
    euribor_6m.add_fixing(fixing_date, 0.01)

    assert not euribor_3m.has_historical_fixing(fixing_date)
    assert euribor_6m.has_historical_fixing(fixing_date)
    assert euribor_6m_clone.has_historical_fixing(fixing_date)

    euribor_6m.clear_histories()

    assert not euribor_3m.has_historical_fixing(fixing_date)
    assert not euribor_6m.has_historical_fixing(fixing_date)
    assert not euribor_6m_clone.has_historical_fixing(fixing_date)


def test_tenor_normalization_gives_same_name_for_12m_and_1y() -> None:
    from qlpy.indexes.ibor import IborIndex

    calendar = Calendar.target()
    index_12m = IborIndex(
        family_name="foo",
        tenor=relativedelta(months=12),
        fixing_days=2,
        fixing_calendar=calendar,
        day_count=Actual360(),
    )
    index_1y = IborIndex(
        family_name="foo",
        tenor=relativedelta(years=1),
        fixing_days=2,
        fixing_calendar=calendar,
        day_count=Actual360(),
    )

    assert index_12m.name == index_1y.name


def test_tenor_normalization_avoids_mixed_tenor_name_collisions() -> None:
    from qlpy.indexes.ibor import IborIndex

    calendar = Calendar.target()
    index_1y = IborIndex(
        family_name="foo",
        tenor=relativedelta(years=1),
        fixing_days=2,
        fixing_calendar=calendar,
        day_count=Actual360(),
    )
    index_1y6m = IborIndex(
        family_name="foo",
        tenor=relativedelta(years=1, months=6),
        fixing_days=2,
        fixing_calendar=calendar,
        day_count=Actual360(),
    )
    index_18m = IborIndex(
        family_name="foo",
        tenor=relativedelta(months=18),
        fixing_days=2,
        fixing_calendar=calendar,
        day_count=Actual360(),
    )

    assert index_1y6m.name == index_18m.name
    assert index_1y.name != index_1y6m.name


def test_ibor_forecast_fixing_uses_index_day_count() -> None:
    from qlpy.curves.flat_forward import FlatForward
    from qlpy.indexes.ibor import IborIndex

    reference_date = date(2024, 1, 2)
    curve = FlatForward(
        reference_date=reference_date,
        forward_rate=0.03,
        day_count=Actual365Fixed(),
    )
    index = IborIndex(
        family_name="foo",
        tenor=relativedelta(months=3),
        fixing_days=2,
        fixing_calendar=Calendar.target(),
        day_count=Actual360(),
        yield_curve=curve,
    )

    fixing_date = date(2024, 1, 3)
    start_date = index.value_date(fixing_date)
    end_date = index.maturity_date(start_date)
    accrual = Actual360().year_fraction(start_date, end_date)
    expected = (curve.discount(start_date) / curve.discount(end_date) - 1.0) / accrual

    assert index.forecast_fixing(fixing_date) == pytest.approx(expected)


def test_day_tenors_keep_increasing_maturity_dates() -> None:
    from qlpy.indexes.ibor import IborIndex

    calendar = Calendar.target()
    index_6d = IborIndex(
        family_name="foo",
        tenor=relativedelta(days=6),
        fixing_days=2,
        fixing_calendar=calendar,
        day_count=Actual360(),
    )
    index_7d = IborIndex(
        family_name="foo",
        tenor=relativedelta(days=7),
        fixing_days=2,
        fixing_calendar=calendar,
        day_count=Actual360(),
    )

    fixing_date = date(2023, 4, 28)
    assert index_6d.maturity_date(fixing_date) < index_7d.maturity_date(fixing_date)


def test_custom_ibor_index_calendars_drive_value_fixing_and_maturity_dates() -> None:
    from qlpy.indexes.ibor import IborIndex

    fixing_calendar = Calendar(name="Fixings", weekend_days=set(), holiday_set={date(2025, 1, 8)})
    value_calendar = Calendar(name="Value", weekend_days=set(), holiday_set={date(2025, 1, 21)})
    maturity_calendar = Calendar(
        name="Maturity",
        weekend_days=set(),
        holiday_set={date(2025, 1, 7), date(2025, 1, 15), date(2025, 4, 23), date(2025, 4, 30)},
    )

    index = IborIndex(
        family_name="Custom Ibor",
        tenor=relativedelta(months=3),
        fixing_days=2,
        fixing_calendar=fixing_calendar,
        day_count=Actual360(),
        value_calendar=value_calendar,
        maturity_calendar=maturity_calendar,
        business_day_convention=BusinessDayConvention.MODIFIED_FOLLOWING,
        end_of_month=True,
    )

    with pytest.raises(ValueError, match="Fixing date 2025-01-08 is not valid"):
        index.value_date(date(2025, 1, 8))

    assert index.value_date(date(2025, 1, 7)) == date(2025, 1, 9)
    assert index.value_date(date(2025, 1, 13)) == date(2025, 1, 16)
    assert index.value_date(date(2025, 1, 20)) == date(2025, 1, 23)

    assert index.fixing_date(date(2025, 1, 23)) == date(2025, 1, 20)
    assert index.fixing_date(date(2025, 1, 16)) == date(2025, 1, 14)
    assert index.fixing_date(date(2025, 1, 10)) == date(2025, 1, 7)

    assert index.maturity_date(date(2025, 1, 23)) == date(2025, 4, 24)
    assert index.maturity_date(date(2025, 1, 30)) == date(2025, 4, 29)
    assert index.maturity_date(date(2025, 2, 28)) == date(2025, 5, 31)
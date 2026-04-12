from datetime import date

import pytest
from dateutil.relativedelta import relativedelta

from qlpy.curves.flat_forward import FlatForward
from qlpy.indexes.ibor import IborIndex
from qlpy.time import Actual360, Actual365Fixed, BusinessDayConvention, Thirty360, Calendar


@pytest.fixture
def curve() -> FlatForward:
    return FlatForward(
        reference_date=date(2024, 1, 2),
        forward_rate=0.029,
        day_count=Actual365Fixed(),
    )


@pytest.fixture
def index(curve: FlatForward) -> IborIndex:
    return IborIndex(
        family_name="Euribor",
        tenor=relativedelta(months=6),
        fixing_days=2,
        fixing_calendar=Calendar.target(),
        day_count=Actual360(),
        yield_curve=curve,
    )


def test_swap_rate_helper_spot_date_matches_index_value_date(curve: FlatForward, index: IborIndex) -> None:
    from qlpy.helpers.swap import SwapRateHelper

    helper = SwapRateHelper(
        quote=0.029,
        reference_date=curve.reference_date,
        tenor=relativedelta(years=5),
        float_index=index,
        fixed_leg_tenor=relativedelta(months=12),
        fixed_day_count=Thirty360("BondBasis"),
    )

    expected_spot = index.value_date(curve.reference_date)
    assert helper.start_date == expected_spot


def test_swap_rate_helper_last_relevant_date_matches_maturity(curve: FlatForward, index: IborIndex) -> None:
    from qlpy.helpers.swap import SwapRateHelper

    helper = SwapRateHelper(
        quote=0.029,
        reference_date=curve.reference_date,
        tenor=relativedelta(years=3),
        float_index=index,
        fixed_leg_tenor=relativedelta(months=12),
        fixed_day_count=Thirty360("BondBasis"),
    )

    assert helper.latest_date == helper.end_date
    assert helper.pillar_date == helper.end_date


def test_swap_rate_helper_implied_quote_is_par_swap_rate(curve: FlatForward, index: IborIndex) -> None:
    from qlpy.helpers.swap import SwapRateHelper

    helper = SwapRateHelper(
        quote=0.029,
        reference_date=curve.reference_date,
        tenor=relativedelta(years=4),
        float_index=index,
        fixed_leg_tenor=relativedelta(months=12),
        fixed_day_count=Thirty360("BondBasis"),
    )

    implied = helper.implied_quote(curve)
    instrument = helper.instrument(fixed_rate=implied)
    assert instrument.npv(discount_curve=curve, forward_curve=curve) == pytest.approx(0.0, abs=1e-8, rel=1e-9)


def test_dated_swap_helper_uses_explicit_dates(curve: FlatForward, index: IborIndex) -> None:
    from qlpy.helpers.swap import SwapRateHelper

    start_date = date(2024, 4, 15)
    end_date = date(2029, 4, 15)
    helper = SwapRateHelper.from_dates(
        quote=0.029,
        start_date=start_date,
        end_date=end_date,
        float_index=index,
        fixed_leg_tenor=relativedelta(months=12),
        fixed_day_count=Thirty360("BondBasis"),
    )

    assert helper.earliest_date == start_date
    assert helper.latest_date == end_date
    assert helper.pillar_date == end_date
    assert helper.implied_quote(curve) == pytest.approx(
        helper.instrument().fair_rate(discount_curve=curve, forward_curve=curve),
        abs=1e-12,
        rel=1e-12,
    )


def test_swap_rate_helper_allows_non_business_reference_date(curve: FlatForward, index: IborIndex) -> None:
    from qlpy.helpers.swap import SwapRateHelper

    reference_date = date(2024, 1, 6)
    helper = SwapRateHelper(
        quote=0.029,
        reference_date=reference_date,
        tenor=relativedelta(years=5),
        float_index=index,
        fixed_leg_tenor=relativedelta(months=12),
        fixed_day_count=Thirty360("BondBasis"),
    )

    rolled_fixing_date = index.fixing_calendar.adjust(reference_date, BusinessDayConvention.FOLLOWING)
    expected_spot = index.value_date(rolled_fixing_date)
    assert helper.start_date == expected_spot


def test_dated_swap_helper_rejects_non_increasing_dates(index: IborIndex) -> None:
    from qlpy.helpers.swap import SwapRateHelper

    with pytest.raises(ValueError, match="SwapRateHelper requires start_date before end_date"):
        SwapRateHelper.from_dates(
            quote=0.029,
            start_date=date(2024, 4, 15),
            end_date=date(2024, 4, 15),
            float_index=index,
            fixed_leg_tenor=relativedelta(months=12),
            fixed_day_count=Thirty360("BondBasis"),
        )

from datetime import date

import pytest
from dateutil.relativedelta import relativedelta

from qlpy.curves.flat_forward import FlatForward
from qlpy.time import Actual360, Actual365Fixed, BusinessDayConvention, Calendar


@pytest.fixture
def curve() -> FlatForward:
    return FlatForward(
        reference_date=date(2024, 1, 2),
        forward_rate=0.03,
        day_count=Actual365Fixed(),
    )


def test_deposit_helper_implied_quote_matches_discount_ratio(curve: FlatForward) -> None:
    from qlpy.helpers.deposit import DepositRateHelper

    helper = DepositRateHelper(
        quote=0.03,
        reference_date=curve.reference_date,
        tenor=relativedelta(months=3),
        fixing_days=2,
        calendar=Calendar.target(),
        day_count=Actual360(),
        convention=BusinessDayConvention.MODIFIED_FOLLOWING,
    )

    start_date = helper.start_date
    end_date = helper.end_date
    accrual = helper.day_count.year_fraction(start_date, end_date)
    expected = (curve.discount(start_date) / curve.discount(end_date) - 1.0) / accrual

    assert helper.implied_quote(curve) == pytest.approx(expected, abs=1e-12, rel=1e-12)


def test_deposit_for_dates_uses_explicit_dates_and_metadata(curve: FlatForward) -> None:
    from qlpy.helpers.deposit import DepositRateHelper

    start_date = date(2024, 4, 15)
    end_date = date(2024, 7, 15)
    helper = DepositRateHelper.from_dates(
        quote=0.03,
        start_date=start_date,
        end_date=end_date,
        day_count=Actual360(),
    )

    assert helper.earliest_date == start_date
    assert helper.latest_date == end_date
    assert helper.pillar_date == end_date
    accrual = helper.day_count.year_fraction(start_date, end_date)
    expected = (curve.discount(start_date) / curve.discount(end_date) - 1.0) / accrual
    assert helper.implied_quote(curve) == pytest.approx(expected, rel=1e-12, abs=1e-12)


def test_deposit_for_dates_rejects_non_increasing_dates() -> None:
    from qlpy.helpers.deposit import DepositRateHelper

    with pytest.raises(ValueError, match="DepositRateHelper requires start_date before end_date"):
        DepositRateHelper.from_dates(
            quote=0.03,
            start_date=date(2024, 4, 15),
            end_date=date(2024, 4, 15),
            day_count=Actual360(),
        )

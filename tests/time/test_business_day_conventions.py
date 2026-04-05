from datetime import date

from dateutil.relativedelta import relativedelta
import pytest

from qlpy.time import BusinessDayConvention, Calendar


@pytest.mark.parametrize(
    "convention,start,period,end_of_month,expected",
    [
        (
            BusinessDayConvention.FOLLOWING,
            date(2015, 2, 3),
            relativedelta(months=1),
            False,
            date(2015, 3, 3),
        ),
        (
            BusinessDayConvention.FOLLOWING,
            date(2015, 2, 3),
            relativedelta(days=4),
            False,
            date(2015, 2, 9),
        ),
        (
            BusinessDayConvention.FOLLOWING,
            date(2015, 1, 31),
            relativedelta(months=1),
            True,
            date(2015, 2, 27),
        ),
        (
            BusinessDayConvention.FOLLOWING,
            date(2015, 1, 31),
            relativedelta(months=1),
            False,
            date(2015, 3, 2),
        ),
        (
            BusinessDayConvention.MODIFIED_FOLLOWING,
            date(2015, 1, 31),
            relativedelta(months=1),
            False,
            date(2015, 2, 27),
        ),
        (
            BusinessDayConvention.PRECEDING,
            date(2015, 3, 3),
            relativedelta(months=-1),
            False,
            date(2015, 2, 3),
        ),
        (
            BusinessDayConvention.PRECEDING,
            date(2015, 2, 3),
            relativedelta(days=-2),
            False,
            date(2015, 1, 30),
        ),
        (
            BusinessDayConvention.MODIFIED_PRECEDING,
            date(2015, 3, 1),
            relativedelta(months=-1),
            False,
            date(2015, 2, 2),
        ),
        (
            BusinessDayConvention.UNADJUSTED,
            date(2015, 1, 31),
            relativedelta(months=1),
            True,
            date(2015, 2, 28),
        ),
    ],
)
def test_business_day_convention_cases(
    convention: BusinessDayConvention,
    start: date,
    period: relativedelta,
    end_of_month: bool,
    expected: date,
) -> None:
    calendar = Calendar(name="WeekendCalendar")
    result = calendar.advance(start, period, convention, end_of_month=end_of_month)
    assert result == expected


def test_business_days_between_counts_business_days_only() -> None:
    calendar = Calendar.target()

    assert calendar.business_days_between(date(2024, 1, 1), date(2024, 1, 8)) == 4
    assert (
        calendar.business_days_between(
            date(2024, 1, 1),
            date(2024, 1, 8),
            include_first=True,
            include_last=True,
        )
        == 5
    )

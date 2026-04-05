from datetime import date, timedelta

from dateutil.relativedelta import relativedelta
import pytest

from qlpy.time import BusinessDayConvention, Calendar, DateGenerationRule, Schedule


def test_daily_schedule_skips_weekend_duplicates() -> None:
    calendar = Calendar.target()
    start = date(2012, 1, 17)
    end = start + timedelta(days=7)

    schedule = Schedule(
        effective_date=start,
        termination_date=end,
        tenor=relativedelta(days=1),
        calendar=calendar,
        convention=BusinessDayConvention.PRECEDING,
        rule=DateGenerationRule.FORWARD,
    )

    assert schedule.dates() == [
        date(2012, 1, 17),
        date(2012, 1, 18),
        date(2012, 1, 19),
        date(2012, 1, 20),
        date(2012, 1, 23),
        date(2012, 1, 24),
    ]


def test_eom_adjustment_unadjusted_matches_month_ends() -> None:
    calendar = Calendar.target()
    start = date(2024, 2, 29)
    end = date(2025, 2, 28)

    schedule = Schedule(
        effective_date=start,
        termination_date=end,
        tenor=relativedelta(months=1),
        calendar=calendar,
        convention=BusinessDayConvention.UNADJUSTED,
        rule=DateGenerationRule.FORWARD,
        end_of_month=True,
    )

    assert schedule.dates() == [
        date(2024, 2, 29),
        date(2024, 3, 31),
        date(2024, 4, 30),
        date(2024, 5, 31),
        date(2024, 6, 30),
        date(2024, 7, 31),
        date(2024, 8, 31),
        date(2024, 9, 30),
        date(2024, 10, 31),
        date(2024, 11, 30),
        date(2024, 12, 31),
        date(2025, 1, 31),
        date(2025, 2, 28),
    ]


def test_eom_adjustment_following_respects_month_boundary_rule() -> None:
    calendar = Calendar.target()
    start = date(2024, 2, 29)
    end = date(2025, 2, 28)

    schedule = Schedule(
        effective_date=start,
        termination_date=end,
        tenor=relativedelta(months=1),
        calendar=calendar,
        convention=BusinessDayConvention.FOLLOWING,
        rule=DateGenerationRule.FORWARD,
        end_of_month=True,
    )

    assert schedule.dates() == [
        date(2024, 2, 29),
        date(2024, 4, 2),
        date(2024, 4, 30),
        date(2024, 5, 31),
        date(2024, 7, 1),
        date(2024, 7, 31),
        date(2024, 9, 2),
        date(2024, 9, 30),
        date(2024, 10, 31),
        date(2024, 12, 2),
        date(2024, 12, 31),
        date(2025, 1, 31),
        date(2025, 2, 28),
    ]


def test_eom_adjustment_modified_preceding_stays_in_month() -> None:
    calendar = Calendar.target()
    start = date(2024, 2, 29)
    end = date(2025, 2, 28)

    schedule = Schedule(
        effective_date=start,
        termination_date=end,
        tenor=relativedelta(months=1),
        calendar=calendar,
        convention=BusinessDayConvention.MODIFIED_PRECEDING,
        rule=DateGenerationRule.FORWARD,
        end_of_month=True,
    )

    assert schedule.dates() == [
        date(2024, 2, 29),
        date(2024, 3, 28),
        date(2024, 4, 30),
        date(2024, 5, 31),
        date(2024, 6, 28),
        date(2024, 7, 31),
        date(2024, 8, 30),
        date(2024, 9, 30),
        date(2024, 10, 31),
        date(2024, 11, 29),
        date(2024, 12, 31),
        date(2025, 1, 31),
        date(2025, 2, 28),
    ]


@pytest.mark.parametrize(
    "tenor",
    [
        relativedelta(),
        relativedelta(days=0),
        relativedelta(months=-1),
        relativedelta(days=-2),
    ],
)
def test_forward_schedule_rejects_non_positive_tenor(tenor: relativedelta) -> None:
    calendar = Calendar.target()

    with pytest.raises(ValueError, match="strictly positive tenor"):
        Schedule(
            effective_date=date(2024, 1, 1),
            termination_date=date(2024, 2, 1),
            tenor=tenor,
            calendar=calendar,
            convention=BusinessDayConvention.FOLLOWING,
            rule=DateGenerationRule.FORWARD,
        )


def test_four_weeks_tenor_produces_regular_steps() -> None:
    calendar = Calendar.target()

    schedule = Schedule(
        effective_date=date(2024, 1, 3),
        termination_date=date(2024, 3, 27),
        tenor=relativedelta(weeks=4),
        calendar=calendar,
        convention=BusinessDayConvention.UNADJUSTED,
        rule=DateGenerationRule.FORWARD,
    )

    assert schedule.dates() == [
        date(2024, 1, 3),
        date(2024, 1, 31),
        date(2024, 2, 28),
        date(2024, 3, 27),
    ]


def test_once_frequency_style_schedule_has_only_start_and_end() -> None:
    calendar = Calendar.target()

    schedule = Schedule(
        effective_date=date(2024, 1, 1),
        termination_date=date(2024, 6, 1),
        tenor=relativedelta(years=5),
        calendar=calendar,
        convention=BusinessDayConvention.UNADJUSTED,
        rule=DateGenerationRule.FORWARD,
    )

    assert schedule.dates() == [date(2024, 1, 1), date(2024, 6, 1)]


def test_forward_schedule_truncation_with_first_and_next_to_last_dates() -> None:
    calendar = Calendar.target()

    schedule = Schedule(
        effective_date=date(2024, 1, 1),
        termination_date=date(2024, 12, 31),
        tenor=relativedelta(months=3),
        calendar=calendar,
        convention=BusinessDayConvention.UNADJUSTED,
        rule=DateGenerationRule.FORWARD,
        first_date=date(2024, 2, 15),
        next_to_last_date=date(2024, 10, 15),
    )

    assert schedule.dates() == [
        date(2024, 1, 1),
        date(2024, 2, 15),
        date(2024, 5, 15),
        date(2024, 8, 15),
        date(2024, 10, 15),
        date(2024, 12, 31),
    ]

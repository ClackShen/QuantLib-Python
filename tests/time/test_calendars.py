from datetime import date

from qlpy.time import (
    Calendar,
    GermanyMarket,
    JointCalendarRule,
    UKMarket,
    USMarket,
)


def test_weekends_only_marks_only_weekends_as_holidays() -> None:
    calendar = Calendar.weekendsonly()

    assert not calendar.is_business_day(date(2024, 1, 6))
    assert calendar.is_business_day(date(2024, 1, 8))


def test_null_calendar_has_no_holidays() -> None:
    calendar = Calendar.nullcalendar()

    assert calendar.is_business_day(date(2024, 1, 6))
    assert calendar.is_business_day(date(2024, 12, 25))


def test_target_known_holidays() -> None:
    calendar = Calendar.target()

    assert not calendar.is_business_day(date(2004, 4, 9))
    assert not calendar.is_business_day(date(2004, 4, 12))
    assert calendar.is_business_day(date(2004, 4, 13))


def test_germany_markets_known_differences() -> None:
    frankfurt = Calendar.germany(GermanyMarket.FRANKFURT)
    xetra = Calendar.germany(GermanyMarket.XETRA)
    eurex = Calendar.germany(GermanyMarket.EUREX)

    assert not frankfurt.is_business_day(date(2004, 4, 9))
    assert not xetra.is_business_day(date(2004, 4, 9))
    assert not eurex.is_business_day(date(2004, 4, 9))

    assert frankfurt.is_business_day(date(2004, 12, 31))
    assert xetra.is_business_day(date(2004, 12, 31))
    assert not eurex.is_business_day(date(2004, 12, 31))


def test_uk_settlement_known_holidays() -> None:
    calendar = Calendar.unitedkingdom(UKMarket.SETTLEMENT)

    assert not calendar.is_business_day(date(2023, 5, 8))
    assert not calendar.is_business_day(date(2024, 5, 6))
    assert calendar.is_business_day(date(2024, 5, 7))


def test_uk_settlement_christmas_boxing_substitution_collision_years() -> None:
    calendar = Calendar.unitedkingdom(UKMarket.SETTLEMENT)

    # 2016: Christmas on Sunday, Boxing Day on Monday.
    assert not calendar.is_business_day(date(2016, 12, 26))
    assert not calendar.is_business_day(date(2016, 12, 27))

    # 2021: Christmas on Saturday, Boxing Day on Sunday.
    assert not calendar.is_business_day(date(2021, 12, 27))
    assert not calendar.is_business_day(date(2021, 12, 28))


def test_united_states_markets_known_behavior() -> None:
    settlement = Calendar.unitedstates(USMarket.SETTLEMENT)
    government = Calendar.unitedstates(USMarket.GOVERNMENT_BOND)
    nyse = Calendar.unitedstates(USMarket.NYSE)

    assert not settlement.is_business_day(date(2024, 10, 14))
    assert not government.is_business_day(date(2024, 3, 29))
    assert not nyse.is_business_day(date(2024, 3, 29))
    assert nyse.is_business_day(date(2024, 10, 14))


def test_us_settlement_new_year_observation_when_jan_1_is_saturday() -> None:
    settlement = Calendar.unitedstates(USMarket.SETTLEMENT)

    # Jan 1, 2022 was Saturday. Holiday observed on Fri Dec 31, 2021.
    assert not settlement.is_business_day(date(2021, 12, 31))
    assert settlement.is_business_day(date(2022, 1, 3))


def test_us_nyse_new_year_observation_when_jan_1_is_saturday() -> None:
    nyse = Calendar.unitedstates(USMarket.NYSE)

    # QuantLib NYSE: no Friday substitution for Jan 1 on Saturday.
    assert nyse.is_business_day(date(2021, 12, 31))
    assert nyse.is_business_day(date(2022, 1, 3))


def test_us_government_bond_new_year_observation_when_jan_1_is_saturday() -> None:
    government = Calendar.unitedstates(USMarket.GOVERNMENT_BOND)

    # QuantLib GovernmentBond: no Friday substitution for Jan 1 on Saturday.
    assert government.is_business_day(date(2021, 12, 31))
    assert government.is_business_day(date(2022, 1, 3))


def test_joint_calendar_join_rules() -> None:
    target = Calendar.target()
    us_settlement = Calendar.unitedstates(USMarket.SETTLEMENT)

    join_holidays = Calendar.jointcalendar(
        [target, us_settlement],
        JointCalendarRule.JOIN_HOLIDAYS,
    )
    join_business_days = Calendar.jointcalendar(
        [target, us_settlement],
        JointCalendarRule.JOIN_BUSINESS_DAYS,
    )

    # Columbus Day: US holiday, TARGET business day.
    date_under_test = date(2004, 10, 11)
    assert not join_holidays.is_business_day(date_under_test)
    assert join_business_days.is_business_day(date_under_test)


def test_nyse_historical_special_closures() -> None:
    nyse = Calendar.unitedstates(USMarket.NYSE)

    # Hurricane Sandy
    assert not nyse.is_business_day(date(2012, 10, 29))
    assert not nyse.is_business_day(date(2012, 10, 30))

    # September 11 closures
    assert not nyse.is_business_day(date(2001, 9, 11))
    assert not nyse.is_business_day(date(2001, 9, 12))
    assert not nyse.is_business_day(date(2001, 9, 13))
    assert not nyse.is_business_day(date(2001, 9, 14))

    # President Reagan's funeral
    assert not nyse.is_business_day(date(2004, 6, 11))

    # Nearby normal business day sanity check.
    assert nyse.is_business_day(date(2004, 6, 10))

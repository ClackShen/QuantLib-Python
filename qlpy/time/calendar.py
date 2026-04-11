from __future__ import annotations

import calendar as pycalendar
from dataclasses import dataclass, field
from datetime import date, timedelta
from enum import Enum
from typing import Callable, Sequence

from dateutil.easter import easter
from dateutil.relativedelta import relativedelta

from qlpy.time.enums import BusinessDayConvention


def _is_month_end(value: date) -> bool:
    return value.day == pycalendar.monthrange(value.year, value.month)[1]


def _nth_weekday_of_month(year: int, month: int, weekday: int, n: int) -> date:
    current = date(year, month, 1)
    count = 0
    while current.month == month:
        if current.weekday() == weekday:
            count += 1
            if count == n:
                return current
        current = current + timedelta(days=1)
    raise ValueError("Requested weekday occurrence does not exist")


def _last_weekday_of_month(year: int, month: int, weekday: int) -> date:
    day = pycalendar.monthrange(year, month)[1]
    current = date(year, month, day)
    while current.weekday() != weekday:
        current = current + timedelta(days=-1)
    return current


def _easter_monday(year: int) -> date:
    return easter(year) + timedelta(days=1)


def _moved_new_year(year: int) -> date:
    new_year = date(year, 1, 1)
    if new_year.weekday() == 5:
        return new_year + timedelta(days=2)
    if new_year.weekday() == 6:
        return new_year + timedelta(days=1)
    return new_year


def _moved_christmas(year: int) -> date:
    christmas = date(year, 12, 25)
    if christmas.weekday() == 5:
        return date(year, 12, 27)
    if christmas.weekday() == 6:
        return date(year, 12, 26)
    return christmas


def _moved_boxing_day(year: int) -> date:
    boxing = date(year, 12, 26)
    if boxing.weekday() == 5:
        return date(year, 12, 28)
    if boxing.weekday() == 6:
        return date(year, 12, 27)
    return boxing


def _is_uk_christmas_or_boxing_holiday(value: date) -> bool:
    if value.month != 12:
        return False

    # QuantLib UK rules:
    # Christmas: Dec 25 or Dec 27 when Monday/Tuesday.
    if value.day == 25:
        return True
    if value.day == 27 and value.weekday() in {0, 1}:
        return True

    # Boxing Day: Dec 26 or Dec 28 when Monday/Tuesday.
    if value.day == 26:
        return True
    if value.day == 28 and value.weekday() in {0, 1}:
        return True

    return False


def _is_juneteenth_observed(value: date) -> bool:
    if value.year < 2022:
        return False
    if value.month != 6:
        return False
    if value.day == 19:
        return True
    if value.day == 20 and value.weekday() == 0:
        return True
    if value.day == 18 and value.weekday() == 4:
        return True
    return False


def _is_veterans_day_observed(value: date) -> bool:
    if value.month != 11:
        return False
    if value.day == 11:
        return True
    if value.day == 12 and value.weekday() == 0:
        return True
    if value.day == 10 and value.weekday() == 4:
        return True
    return False


def _is_veterans_day_no_saturday_substitution(value: date) -> bool:
    if value.month != 11:
        return False
    if value.day == 11:
        return True
    if value.day == 12 and value.weekday() == 0:
        return True
    return False


def _is_us_new_year_holiday_settlement(value: date) -> bool:
    year = value.year

    jan1 = date(year, 1, 1)
    if value == jan1:
        return True
    if jan1.weekday() == 6 and value == date(year, 1, 2):
        return True

    # Jan 1 of next year on Saturday is observed on Dec 31 of current year.
    next_jan1 = date(year + 1, 1, 1)
    if next_jan1.weekday() == 5 and value == date(year, 12, 31):
        return True

    return False


def _is_us_new_year_holiday_no_friday_substitution(value: date) -> bool:
    year = value.year
    jan1 = date(year, 1, 1)
    if value == jan1:
        return True
    if jan1.weekday() == 6 and value == date(year, 1, 2):
        return True
    return False


def _is_us_federal_holiday(value: date) -> bool:
    if _is_us_new_year_holiday_settlement(value):
        return True

    year = value.year

    mlk = _nth_weekday_of_month(year, 1, 0, 3)
    if year >= 1983 and value == mlk:
        return True

    washington = _nth_weekday_of_month(year, 2, 0, 3)
    if value == washington:
        return True

    memorial = _last_weekday_of_month(year, 5, 0)
    if value == memorial:
        return True

    if _is_juneteenth_observed(value):
        return True

    independence = date(year, 7, 4)
    if value == independence:
        return True
    if independence.weekday() == 6 and value == date(year, 7, 5):
        return True
    if independence.weekday() == 5 and value == date(year, 7, 3):
        return True

    labor_day = _nth_weekday_of_month(year, 9, 0, 1)
    if value == labor_day:
        return True

    columbus_day = _nth_weekday_of_month(year, 10, 0, 2)
    if value == columbus_day:
        return True

    if _is_veterans_day_observed(value):
        return True

    thanksgiving = _nth_weekday_of_month(year, 11, 3, 4)
    if value == thanksgiving:
        return True

    christmas = date(year, 12, 25)
    if value == christmas:
        return True
    if christmas.weekday() == 6 and value == date(year, 12, 26):
        return True
    if christmas.weekday() == 5 and value == date(year, 12, 24):
        return True

    return False


class GermanyMarket(Enum):
    """Supported German market holiday sets."""

    FRANKFURT = "frankfurt"
    XETRA = "xetra"
    EUREX = "eurex"


class UKMarket(Enum):
    """Supported United Kingdom market holiday sets."""

    SETTLEMENT = "settlement"


class USMarket(Enum):
    """Supported United States market holiday sets."""

    SETTLEMENT = "settlement"
    GOVERNMENT_BOND = "government_bond"
    NYSE = "nyse"


class JointCalendarRule(Enum):
    """Rules for combining business-day results across calendars."""

    JOIN_HOLIDAYS = "join_holidays"
    JOIN_BUSINESS_DAYS = "join_business_days"


_NYSE_SPECIAL_CLOSURES: set[date] = {
    date(2012, 10, 29),
    date(2012, 10, 30),
    date(2004, 6, 11),
    date(2001, 9, 11),
    date(2001, 9, 12),
    date(2001, 9, 13),
    date(2001, 9, 14),
}


def _advance_unadjusted(value: date, tenor: relativedelta, end_of_month: bool) -> date:
    shifted = value + tenor
    if end_of_month and _is_month_end(value):
        shifted = shifted + relativedelta(day=31)
    return shifted


@dataclass(frozen=True)
class Calendar:
    """Business calendar with weekend/holiday rules and date adjustments."""

    name: str
    weekend_days: set[int] = field(default_factory=lambda: {5, 6})
    holiday_set: set[date] = field(default_factory=set)
    business_day_rule: Callable[[date], bool] | None = None

    @staticmethod
    def target() -> "Calendar":
        """Return the TARGET interbank settlement calendar."""

        return Calendar(name="TARGET", business_day_rule=_is_target_business_day)

    @staticmethod
    def weekendsonly() -> "Calendar":
        """Return a calendar where only weekends are non-business days."""

        return Calendar(name="WeekendsOnly")

    @staticmethod
    def nullcalendar() -> "Calendar":
        """Return a calendar with no holidays and no weekends."""

        return Calendar(name="NullCalendar", weekend_days=set(), business_day_rule=lambda _: True)

    @staticmethod
    def germany(market: GermanyMarket = GermanyMarket.FRANKFURT) -> "Calendar":
        """Return a Germany calendar for the selected market."""

        return Calendar(name=f"Germany({market.value})", business_day_rule=_build_germany_rule(market))

    @staticmethod
    def unitedkingdom(market: UKMarket = UKMarket.SETTLEMENT) -> "Calendar":
        """Return a United Kingdom calendar for the selected market."""

        if market != UKMarket.SETTLEMENT:
            raise ValueError(f"Unsupported UK market: {market}")
        return Calendar(name="UnitedKingdom(settlement)", business_day_rule=_is_uk_settlement_business_day)

    @staticmethod
    def unitedstates(market: USMarket = USMarket.SETTLEMENT) -> "Calendar":
        """Return a United States calendar for the selected market."""

        return Calendar(name=f"UnitedStates({market.value})", business_day_rule=_build_us_rule(market))

    @staticmethod
    def jointcalendar(calendars: Sequence["Calendar"], rule: JointCalendarRule) -> "Calendar":
        """Return a calendar composed from multiple calendars using a join rule."""

        if not calendars:
            raise ValueError("JointCalendar requires at least one base calendar")
        names = ",".join(c.name for c in calendars)
        return Calendar(name=f"JointCalendar({names})", business_day_rule=_build_joint_rule(calendars, rule))

    def is_business_day(self, value: date) -> bool:
        """Return whether the given date is a business day."""

        if self.business_day_rule is not None:
            return self.business_day_rule(value)
        return value.weekday() not in self.weekend_days and value not in self.holiday_set

    def adjust(self, value: date, convention: BusinessDayConvention) -> date:
        """Adjust a date to a business day according to the given convention."""

        if convention == BusinessDayConvention.UNADJUSTED:
            return value
        if self.is_business_day(value):
            return value

        if convention in (BusinessDayConvention.FOLLOWING, BusinessDayConvention.MODIFIED_FOLLOWING):
            adjusted = value
            while not self.is_business_day(adjusted):
                adjusted = adjusted + timedelta(days=1)
            if convention == BusinessDayConvention.MODIFIED_FOLLOWING and adjusted.month != value.month:
                return self.adjust(value, BusinessDayConvention.PRECEDING)
            return adjusted

        if convention in (BusinessDayConvention.PRECEDING, BusinessDayConvention.MODIFIED_PRECEDING):
            adjusted = value
            while not self.is_business_day(adjusted):
                adjusted = adjusted + timedelta(days=-1)
            if convention == BusinessDayConvention.MODIFIED_PRECEDING and adjusted.month != value.month:
                return self.adjust(value, BusinessDayConvention.FOLLOWING)
            return adjusted

        raise ValueError(f"Unsupported business-day convention: {convention}")

    def advance(
        self,
        value: date,
        tenor: relativedelta,
        convention: BusinessDayConvention,
        end_of_month: bool = False,
    ) -> date:
        """Advance a date by a tenor and adjust it using the given convention."""

        advanced = _advance_unadjusted(value, tenor, end_of_month=end_of_month)

        # QuantLib-style EOM advance keeps month-end intent for month/year tenors.
        if (
            end_of_month
            and _is_month_end(value)
            and (tenor.months != 0 or tenor.years != 0)
        ):
            if convention == BusinessDayConvention.UNADJUSTED:
                return advanced
            return self.adjust(advanced, BusinessDayConvention.PRECEDING)

        return self.adjust(advanced, convention)

    def advance_business_days(self, value: date, business_days: int) -> date:
        """Advance a date by a signed number of business days."""

        if business_days == 0:
            return value if self.is_business_day(value) else self.adjust(value, BusinessDayConvention.FOLLOWING)

        step = 1 if business_days > 0 else -1
        remaining = abs(business_days)
        current = value

        while remaining > 0:
            current = current + timedelta(days=step)
            if self.is_business_day(current):
                remaining -= 1

        return current

    def business_days_between(
        self,
        start: date,
        end: date,
        include_first: bool = False,
        include_last: bool = False,
    ) -> int:
        """Count business days between two dates with optional endpoint inclusion."""

        if start == end:
            return int(include_first and include_last and self.is_business_day(start))

        sign = 1
        from_date = start
        to_date = end
        if start > end:
            sign = -1
            from_date = end
            to_date = start

        total = 0
        current = from_date
        while current <= to_date:
            if current == from_date and not include_first:
                current = current + timedelta(days=1)
                continue
            if current == to_date and not include_last:
                current = current + timedelta(days=1)
                continue
            if self.is_business_day(current):
                total += 1
            current = current + timedelta(days=1)

        return sign * total


def _is_target_business_day(value: date) -> bool:
    if value.weekday() >= 5:
        return False

    easter_monday = _easter_monday(value.year)
    good_friday = easter_monday + timedelta(days=-3)

    holidays = {date(value.year, 1, 1), date(value.year, 12, 25)}
    if value.year >= 2000:
        holidays.update(
            {
                good_friday,
                easter_monday,
                date(value.year, 5, 1),
                date(value.year, 12, 26),
            }
        )
    if value.year in {1998, 1999, 2001}:
        holidays.add(date(value.year, 12, 31))

    return value not in holidays


def _build_germany_rule(market: GermanyMarket) -> Callable[[date], bool]:
    def rule(value: date) -> bool:
        if value.weekday() >= 5:
            return False

        easter_monday = _easter_monday(value.year)
        good_friday = easter_monday + timedelta(days=-3)

        holidays = {
            date(value.year, 1, 1),
            good_friday,
            easter_monday,
            date(value.year, 5, 1),
            date(value.year, 12, 24),
            date(value.year, 12, 25),
            date(value.year, 12, 26),
        }

        if market == GermanyMarket.EUREX:
            holidays.add(date(value.year, 12, 31))

        return value not in holidays

    return rule


def _is_uk_settlement_business_day(value: date) -> bool:
    if value.weekday() >= 5:
        return False

    year = value.year
    easter_monday = _easter_monday(year)
    good_friday = easter_monday + timedelta(days=-3)

    holidays = {
        _moved_new_year(year),
        good_friday,
        easter_monday,
    }

    if _is_uk_christmas_or_boxing_holiday(value):
        return False

    # Early May bank holiday with VE day exceptions.
    if year in {1995, 2020}:
        holidays.add(date(year, 5, 8))
    else:
        holidays.add(_nth_weekday_of_month(year, 5, 0, 1))

    # Spring bank holiday and jubilee exceptions.
    if year == 2002:
        holidays.update({date(2002, 6, 3), date(2002, 6, 4)})
    elif year == 2012:
        holidays.update({date(2012, 6, 4), date(2012, 6, 5)})
    elif year == 2022:
        holidays.update({date(2022, 6, 2), date(2022, 6, 3)})
    else:
        holidays.add(_last_weekday_of_month(year, 5, 0))

    holidays.add(_last_weekday_of_month(year, 8, 0))

    if year == 2011:
        holidays.add(date(2011, 4, 29))
    if year == 2022:
        holidays.add(date(2022, 9, 19))
    if year == 2023:
        holidays.add(date(2023, 5, 8))
    if year == 1999:
        holidays.add(date(1999, 12, 31))

    return value not in holidays


def _build_us_rule(market: USMarket) -> Callable[[date], bool]:
    def settlement(value: date) -> bool:
        if value.weekday() >= 5:
            return False
        return not _is_us_federal_holiday(value)

    if market == USMarket.SETTLEMENT:
        return settlement

    if market == USMarket.GOVERNMENT_BOND:
        def government(value: date) -> bool:
            if value.weekday() >= 5:
                return False

            if _is_us_new_year_holiday_no_friday_substitution(value):
                return False

            year = value.year
            easter_monday = _easter_monday(value.year)
            good_friday = easter_monday + timedelta(days=-3)

            mlk = _nth_weekday_of_month(year, 1, 0, 3)
            if year >= 1983 and value == mlk:
                return False

            washington = _nth_weekday_of_month(year, 2, 0, 3)
            if value == washington:
                return False

            if value == good_friday:
                return False

            memorial = _last_weekday_of_month(year, 5, 0)
            if value == memorial:
                return False

            if _is_juneteenth_observed(value):
                return False

            independence = date(year, 7, 4)
            if value == independence:
                return False
            if independence.weekday() == 6 and value == date(year, 7, 5):
                return False
            if independence.weekday() == 5 and value == date(year, 7, 3):
                return False

            labor_day = _nth_weekday_of_month(year, 9, 0, 1)
            if value == labor_day:
                return False

            columbus_day = _nth_weekday_of_month(year, 10, 0, 2)
            if value == columbus_day:
                return False

            if _is_veterans_day_no_saturday_substitution(value):
                return False

            thanksgiving = _nth_weekday_of_month(year, 11, 3, 4)
            if value == thanksgiving:
                return False

            christmas = date(year, 12, 25)
            if value == christmas:
                return False
            if christmas.weekday() == 6 and value == date(year, 12, 26):
                return False
            if christmas.weekday() == 5 and value == date(year, 12, 24):
                return False

            return True

        return government

    if market == USMarket.NYSE:
        def nyse(value: date) -> bool:
            if value.weekday() >= 5:
                return False
            if value in _NYSE_SPECIAL_CLOSURES:
                return False

            if _is_us_new_year_holiday_no_friday_substitution(value):
                return False

            year = value.year
            easter_monday = _easter_monday(year)
            good_friday = easter_monday + timedelta(days=-3)

            holidays = {
                _nth_weekday_of_month(year, 2, 0, 3),  # Washington's birthday
                good_friday,
                _last_weekday_of_month(year, 5, 0),  # Memorial Day
                date(year, 7, 4),
                _nth_weekday_of_month(year, 9, 0, 1),  # Labor Day
                _nth_weekday_of_month(year, 11, 3, 4),  # Thanksgiving
                date(year, 12, 25),
            }

            if year >= 1998:
                holidays.add(_nth_weekday_of_month(year, 1, 0, 3))
            if _is_juneteenth_observed(value):
                holidays.add(value)

            independence = date(year, 7, 4)
            if independence.weekday() == 6:
                holidays.add(date(year, 7, 5))
            if independence.weekday() == 5:
                holidays.add(date(year, 7, 3))

            christmas = date(year, 12, 25)
            if christmas.weekday() == 6:
                holidays.add(date(year, 12, 26))
            if christmas.weekday() == 5:
                holidays.add(date(year, 12, 24))

            return value not in holidays

        return nyse

    raise ValueError(f"Unsupported US market: {market}")


def _build_joint_rule(
    calendars: Sequence[Calendar],
    rule: JointCalendarRule,
) -> Callable[[date], bool]:
    if rule == JointCalendarRule.JOIN_HOLIDAYS:
        return lambda value: all(calendar.is_business_day(value) for calendar in calendars)
    if rule == JointCalendarRule.JOIN_BUSINESS_DAYS:
        return lambda value: any(calendar.is_business_day(value) for calendar in calendars)
    raise ValueError(f"Unsupported joint-calendar rule: {rule}")

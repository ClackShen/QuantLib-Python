from __future__ import annotations

from datetime import date

from dateutil.relativedelta import relativedelta

from qlpy.indexes.base import InterestRateIndex
from qlpy.time import BusinessDayConvention


def _tenor_label(tenor: relativedelta) -> str:
    total_months = tenor.years * 12 + tenor.months
    total_days = tenor.weeks * 7 + tenor.days

    if total_months != 0 and total_days != 0:
        return f"{total_months}M{total_days}D"

    if total_months != 0:
        if total_months % 12 == 0:
            return f"{total_months // 12}Y"
        return f"{total_months}M"

    if total_days:
        return f"{total_days}D"
    raise ValueError("Unsupported tenor: tenor must contain years, months, weeks, or days")


class IborIndex(InterestRateIndex):
    """Generic Ibor index with pluggable fixing, value, and maturity calendars."""

    def __init__(
        self,
        family_name: str,
        tenor: relativedelta,
        fixing_days: int,
        fixing_calendar: object,
        day_count: object,
        yield_curve: object | None = None,
        value_calendar: object | None = None,
        maturity_calendar: object | None = None,
        business_day_convention: BusinessDayConvention = BusinessDayConvention.MODIFIED_FOLLOWING,
        end_of_month: bool = True,
    ) -> None:
        self.family_name = family_name
        self.tenor = tenor
        self.fixing_days = fixing_days
        self.value_calendar = value_calendar or fixing_calendar
        self.maturity_calendar = maturity_calendar or self.value_calendar
        self.business_day_convention = business_day_convention
        self.end_of_month = end_of_month
        super().__init__(
            name=f"{family_name} {_tenor_label(tenor)}",
            fixing_calendar=fixing_calendar,
            day_count=day_count,
            yield_curve=yield_curve,
        )

    def value_date(self, fixing_date: date) -> date:
        """Return the value date implied by a valid fixing date."""

        if not self.is_valid_fixing_date(fixing_date):
            raise ValueError(f"Fixing date {fixing_date} is not valid")
        value_date = self.value_calendar.advance_business_days(fixing_date, self.fixing_days)
        return self.maturity_calendar.adjust(value_date, BusinessDayConvention.FOLLOWING)

    def fixing_date(self, value_date: date) -> date:
        """Return the fixing date corresponding to a value date."""

        candidate = self.value_calendar.advance_business_days(value_date, -self.fixing_days)
        while not self.is_valid_fixing_date(candidate):
            candidate = self.fixing_calendar.advance_business_days(candidate, -1)
        return candidate

    def maturity_date(self, value_date: date) -> date:
        """Return the maturity date corresponding to a value date."""

        total_days = self.tenor.days + self.tenor.weeks * 7
        if self.tenor.years == 0 and self.tenor.months == 0 and total_days > 0:
            return self.maturity_calendar.advance_business_days(value_date, total_days)
        return self.maturity_calendar.advance(
            value_date,
            self.tenor,
            self.business_day_convention,
            end_of_month=self.end_of_month,
        )

    def forecast_fixing(self, fixing_date: date) -> float:
        """Forecast the fixing from the linked yield curve."""

        if self.yield_curve is None:
            raise ValueError(f"Cannot forecast fixing for {self.name} without a yield curve")
        start_date = self.value_date(fixing_date)
        end_date = self.maturity_date(start_date)
        accrual = self.day_count.year_fraction(start_date, end_date)
        if accrual <= 0.0:
            raise ValueError("Forecast fixing requires end_date after start_date")
        return (self.yield_curve.discount(start_date) / self.yield_curve.discount(end_date) - 1.0) / accrual
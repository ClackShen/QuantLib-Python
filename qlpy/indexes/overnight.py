from __future__ import annotations

from datetime import date

from qlpy.indexes.base import InterestRateIndex


class OvernightIndex(InterestRateIndex):
    """Overnight index with one-business-day maturities and compounded accrual support."""

    def value_date(self, fixing_date: date) -> date:
        """Return the overnight value date for a valid fixing date."""

        if not self.is_valid_fixing_date(fixing_date):
            raise ValueError(f"Fixing date {fixing_date} is not valid")
        return fixing_date

    def maturity_date(self, value_date: date) -> date:
        """Return the next business date after the overnight value date."""

        return self.fixing_calendar.advance_business_days(value_date, 1)

    def forecast_fixing(self, fixing_date: date) -> float:
        """Forecast an overnight fixing from the linked direct curve."""

        if self.yield_curve is None:
            raise ValueError(f"Cannot forecast fixing for {self.name} without a yield curve")
        start_date = self.value_date(fixing_date)
        end_date = self.maturity_date(start_date)
        accrual = self.day_count.year_fraction(start_date, end_date)
        return (self.yield_curve.discount(start_date) / self.yield_curve.discount(end_date) - 1.0) / accrual

    def compounded_rate(self, start_date: date, end_date: date, evaluation_date: date) -> float:
        """Return the compounded overnight rate across the accrual window."""

        if end_date <= start_date:
            raise ValueError("compounded_rate requires end_date after start_date")

        compound_factor = 1.0
        current_date = start_date
        while current_date < end_date:
            next_date = self.maturity_date(current_date)
            accrual_end = min(next_date, end_date)
            accrual = self.day_count.year_fraction(current_date, accrual_end)

            if current_date <= evaluation_date and self.has_historical_fixing(current_date):
                rate = self.historical_fixing(current_date)
            else:
                rate = self.forecast_fixing(current_date)

            compound_factor *= 1.0 + rate * accrual
            current_date = next_date

        coupon_accrual = self.day_count.year_fraction(start_date, end_date)
        return (compound_factor - 1.0) / coupon_accrual
from __future__ import annotations

from dataclasses import dataclass

from dateutil.relativedelta import relativedelta

from qlpy.helpers.base import RateHelper
from qlpy.time import BusinessDayConvention


@dataclass(frozen=True)
class FraRateHelper(RateHelper):
    """FRA helper with either month-offset or explicit-date construction."""

    day_count: object

    @property
    def start_date(self):
        """Return FRA start date."""

        return self.earliest_date

    @property
    def end_date(self):
        """Return FRA end date."""

        return self.latest_date

    @classmethod
    def from_dates(cls, quote: float, start_date, end_date, day_count: object) -> "FraRateHelper":
        """Build a dated FRA helper."""

        if start_date >= end_date:
            raise ValueError("FraRateHelper requires start_date before end_date")

        return cls(
            quote=quote,
            earliest_date=start_date,
            latest_date=end_date,
            pillar_date=end_date,
            day_count=day_count,
        )

    def __init__(
        self,
        quote: float,
        reference_date=None,
        months_to_start: int | None = None,
        months_to_end: int | None = None,
        fixing_days: int | None = None,
        calendar: object | None = None,
        day_count: object | None = None,
        convention: BusinessDayConvention = BusinessDayConvention.MODIFIED_FOLLOWING,
        earliest_date=None,
        latest_date=None,
        pillar_date=None,
    ) -> None:
        if day_count is None:
            raise ValueError("FraRateHelper requires a day_count")

        if earliest_date is None or latest_date is None or pillar_date is None:
            if (
                reference_date is None
                or months_to_start is None
                or months_to_end is None
                or fixing_days is None
                or calendar is None
            ):
                raise ValueError(
                    "Month-based FraRateHelper requires reference_date, month offsets, fixing_days, and calendar"
                )
            if months_to_end <= months_to_start:
                raise ValueError("FraRateHelper requires months_to_end > months_to_start")

            spot_date = calendar.advance_business_days(reference_date, fixing_days)
            start_date = calendar.advance(spot_date, relativedelta(months=months_to_start), convention)
            end_date = calendar.advance(spot_date, relativedelta(months=months_to_end), convention)
            earliest_date = start_date
            latest_date = end_date
            pillar_date = end_date

        if earliest_date >= latest_date:
            raise ValueError("FraRateHelper requires earliest_date before latest_date")

        super().__init__(quote=quote, earliest_date=earliest_date, latest_date=latest_date, pillar_date=pillar_date)
        object.__setattr__(self, "day_count", day_count)

    def implied_quote(self, curve: object) -> float:
        """Return simple-compounded implied FRA quote from the curve."""

        accrual = self.day_count.year_fraction(self.start_date, self.end_date)
        if accrual <= 0.0:
            raise ValueError("FRA helper requires positive accrual")
        return (curve.discount(self.start_date) / curve.discount(self.end_date) - 1.0) / accrual

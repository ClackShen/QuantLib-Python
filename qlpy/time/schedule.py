from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, timedelta

from dateutil.relativedelta import relativedelta

from qlpy.time.calendar import Calendar
from qlpy.time.enums import BusinessDayConvention, DateGenerationRule


def _is_one_day_tenor(tenor: relativedelta) -> bool:
    return (
        tenor.days == 1
        and tenor.weeks == 0
        and tenor.months == 0
        and tenor.years == 0
    )


def _is_non_positive_tenor(tenor: relativedelta) -> bool:
    components = [tenor.years, tenor.months, tenor.days, tenor.weeks]
    return all(c == 0 for c in components) or any(c < 0 for c in components)


@dataclass
class Schedule:
    """Generate adjusted coupon dates between effective and termination dates."""

    effective_date: date
    termination_date: date
    tenor: relativedelta
    calendar: Calendar
    convention: BusinessDayConvention
    termination_convention: BusinessDayConvention | None = None
    rule: DateGenerationRule = DateGenerationRule.FORWARD
    end_of_month: bool = False
    first_date: date | None = None
    next_to_last_date: date | None = None
    _dates: list[date] = field(init=False, repr=False)

    def __post_init__(self) -> None:
        """Initialize derived fields and build the schedule date list."""

        self.termination_convention = self.termination_convention or self.convention
        self._dates = self._build_dates()

    def dates(self) -> list[date]:
        """Return a copy of the full adjusted schedule dates."""

        return list(self._dates)

    def start_date(self) -> date:
        """Return the first adjusted schedule date."""

        return self._dates[0]

    def end_date(self) -> date:
        """Return the final adjusted schedule date."""

        return self._dates[-1]

    def has_stubs(self) -> bool:
        """Return whether explicit first or next-to-last stub dates are configured."""

        return self.first_date is not None or self.next_to_last_date is not None

    def _build_dates(self) -> list[date]:
        if self.rule != DateGenerationRule.FORWARD:
            raise ValueError("Only forward generation is implemented in the first slice")
        if _is_non_positive_tenor(self.tenor):
            raise ValueError("Forward schedule generation requires a strictly positive tenor")

        if self.first_date is not None and not (self.effective_date < self.first_date < self.termination_date):
            raise ValueError("first_date must lie strictly between effective_date and termination_date")
        if self.next_to_last_date is not None and not (
            self.effective_date < self.next_to_last_date < self.termination_date
        ):
            raise ValueError("next_to_last_date must lie strictly between effective_date and termination_date")
        if self.first_date and self.next_to_last_date and self.first_date >= self.next_to_last_date:
            raise ValueError("first_date must be before next_to_last_date")

        raw_dates: list[date] = []
        raw_dates.append(self.effective_date)
        current = self.effective_date

        if self.first_date is not None:
            raw_dates.append(self.first_date)
            current = self.first_date

        regular_termination = self.next_to_last_date or self.termination_date

        if _is_one_day_tenor(self.tenor):
            while current < regular_termination:
                current = current + timedelta(days=1)
                raw_dates.append(current)
        else:
            while current < regular_termination:
                next_date = self.calendar.advance(
                    current,
                    self.tenor,
                    BusinessDayConvention.UNADJUSTED,
                    end_of_month=self.end_of_month,
                )
                if next_date >= regular_termination:
                    raw_dates.append(regular_termination)
                    break
                raw_dates.append(next_date)
                current = next_date

        if raw_dates[-1] != self.termination_date:
            raw_dates.append(self.termination_date)

        adjusted_dates: list[date] = []
        for index, raw_date in enumerate(raw_dates):
            convention = self.termination_convention if index == len(raw_dates) - 1 else self.convention
            adjusted = self.calendar.adjust(raw_date, convention)
            if not adjusted_dates or adjusted != adjusted_dates[-1]:
                adjusted_dates.append(adjusted)
        return adjusted_dates

from __future__ import annotations

import calendar as pycalendar
from dataclasses import dataclass
from datetime import date


def _is_month_end(value: date) -> bool:
    return value.day == pycalendar.monthrange(value.year, value.month)[1]


def _is_leap_year(year: int) -> bool:
    return pycalendar.isleap(year)


def _days_in_year(year: int) -> int:
    return 366 if _is_leap_year(year) else 365


def _thirty_360_days(start: date, end: date, convention: str) -> int:
    if convention not in {"USA", "BondBasis", "EurobondBasis"}:
        raise ValueError(f"Unsupported Thirty360 convention: {convention}")

    d1 = start.day
    d2 = end.day

    if convention == "USA":
        if _is_month_end(start) and start.month == 2:
            d1 = 30
        elif d1 == 31:
            d1 = 30

        if _is_month_end(end) and end.month == 2 and d1 >= 30:
            d2 = 30
        elif d2 == 31 and d1 >= 30:
            d2 = 30

    elif convention == "BondBasis":
        if d1 == 31:
            d1 = 30
        if d2 == 31 and d1 == 30:
            d2 = 30

    else:  # EurobondBasis
        if d1 == 31:
            d1 = 30
        if d2 == 31:
            d2 = 30

    return 360 * (end.year - start.year) + 30 * (end.month - start.month) + (d2 - d1)


@dataclass(frozen=True)
class SimpleDayCount:
    """Simple day-count convention with month-based fractions when aligned."""

    name: str = "Simple"

    def year_fraction(self, start: date, end: date) -> float:
        """Return the accrual year fraction between two dates."""

        months = (end.year - start.year) * 12 + (end.month - start.month)
        start_is_eom = _is_month_end(start)
        end_is_eom = _is_month_end(end)

        if start.day == end.day or (start_is_eom and end_is_eom):
            return months / 12.0

        delta_days = (end - start).days
        return delta_days / 365.0


@dataclass(frozen=True)
class Actual365Fixed:
    """Actual/365 (Fixed) day-count convention."""

    name: str = "Actual365Fixed"

    def year_fraction(self, start: date, end: date) -> float:
        """Return day count divided by 365."""

        return (end - start).days / 365.0


@dataclass(frozen=True)
class Actual360:
    """Actual/360 day-count convention."""

    name: str = "Actual360"

    def year_fraction(self, start: date, end: date) -> float:
        """Return day count divided by 360."""

        return (end - start).days / 360.0


@dataclass(frozen=True)
class Thirty360:
    """30/360 day-count convention with selectable market variant."""

    convention: str = "BondBasis"
    name: str = "Thirty360"

    def year_fraction(self, start: date, end: date) -> float:
        """Return 30/360 accrual fraction for the configured convention."""

        return _thirty_360_days(start, end, self.convention) / 360.0


@dataclass(frozen=True)
class ActualActual:
    """Actual/Actual style convention using per-year day denominators."""

    name: str = "ActualActual"

    def year_fraction(self, start: date, end: date) -> float:
        """Return the accrual year fraction by splitting across calendar years."""

        if end < start:
            return -self.year_fraction(end, start)
        if start == end:
            return 0.0

        total = 0.0
        current = start
        while current < end:
            year_end = date(current.year + 1, 1, 1)
            segment_end = end if end <= year_end else year_end
            total += (segment_end - current).days / _days_in_year(current.year)
            current = segment_end
        return total

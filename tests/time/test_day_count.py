from datetime import date

from dateutil.relativedelta import relativedelta
import pytest

from qlpy.time import Actual360, Actual365Fixed, ActualActual, SimpleDayCount, Thirty360


def test_simple_day_count_matches_quarter_half_and_year() -> None:
    day_count = SimpleDayCount()
    start = date(2002, 1, 1)

    assert day_count.year_fraction(start, start + relativedelta(months=3)) == 0.25
    assert day_count.year_fraction(start, start + relativedelta(months=6)) == 0.5
    assert day_count.year_fraction(start, start + relativedelta(years=1)) == 1.0


def test_actual_365_fixed_year_fraction() -> None:
    day_count = Actual365Fixed()
    start = date(2024, 1, 1)
    end = date(2024, 7, 1)
    assert day_count.year_fraction(start, end) == 182.0 / 365.0


def test_actual_360_year_fraction() -> None:
    day_count = Actual360()
    start = date(2024, 1, 1)
    end = date(2024, 7, 1)
    assert day_count.year_fraction(start, end) == 182.0 / 360.0


@pytest.mark.parametrize("convention", ["USA", "BondBasis", "EurobondBasis"])
def test_thirty_360_full_year(convention: str) -> None:
    day_count = Thirty360(convention=convention)
    assert day_count.year_fraction(date(2024, 1, 1), date(2025, 1, 1)) == 1.0


def test_actual_actual_handles_leap_and_non_leap_years() -> None:
    day_count = ActualActual()
    start = date(2019, 7, 1)
    end = date(2020, 7, 1)

    expected = (184.0 / 365.0) + (182.0 / 366.0)
    assert day_count.year_fraction(start, end) == expected

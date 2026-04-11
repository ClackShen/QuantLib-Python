from __future__ import annotations

from abc import ABC, abstractmethod
from bisect import bisect_left
from datetime import date
from math import exp, log
from typing import Sequence

from qlpy.time import Compounding, Frequency


_SUPPORTED_INTERPOLATION_OBJECTIVES = {"zero_rate", "discount_factor"}
_SUPPORTED_INTERPOLATION_METHODS = {"linear", "log_linear"}
_SUPPORTED_INTERPOLATION_PAIRS = {("zero_rate", "linear")}
_FREQUENCIES_PER_YEAR = {
    Frequency.ANNUAL: 1,
    Frequency.SEMIANNUAL: 2,
    Frequency.QUARTERLY: 4,
    Frequency.MONTHLY: 12,
}


def _normalize_compounding(compounding: str | Compounding | None) -> Compounding:
    if compounding is None:
        return Compounding.CONTINUOUS
    if isinstance(compounding, Compounding):
        return compounding
    return Compounding(compounding)


def _normalize_frequency(frequency: Frequency | None) -> Frequency:
    if frequency is None:
        return Frequency.ANNUAL
    return frequency


def _validate_interpolation(interpolation_objective: str, interpolation_method: str) -> None:
    if interpolation_objective not in _SUPPORTED_INTERPOLATION_OBJECTIVES:
        raise ValueError(f"Unsupported interpolation objective: {interpolation_objective}")
    if interpolation_method not in _SUPPORTED_INTERPOLATION_METHODS:
        raise ValueError(f"Unsupported interpolation method: {interpolation_method}")
    if (interpolation_objective, interpolation_method) not in _SUPPORTED_INTERPOLATION_PAIRS:
        raise ValueError(
            "Unsupported interpolation pair: "
            f"objective='{interpolation_objective}', method='{interpolation_method}'"
        )


def discount_factor_from_zero_rate(
    zero_rate: float,
    time: float,
    compounding: str | Compounding | None = None,
    frequency: Frequency | None = None,
) -> float:
    """Convert a zero rate into a discount factor at the given year fraction."""

    if time == 0.0:
        return 1.0

    normalized_compounding = _normalize_compounding(compounding)
    normalized_frequency = _normalize_frequency(frequency)

    if normalized_compounding == Compounding.CONTINUOUS:
        return exp(-zero_rate * time)
    if normalized_compounding == Compounding.SIMPLE:
        return 1.0 / (1.0 + zero_rate * time)

    periods_per_year = _FREQUENCIES_PER_YEAR.get(normalized_frequency)
    if periods_per_year is None:
        raise ValueError(f"Unsupported frequency for compounded conversion: {normalized_frequency.value}")
    return 1.0 / (1.0 + zero_rate / periods_per_year) ** (periods_per_year * time)


def zero_rate_from_discount_factor(
    discount_factor: float,
    time: float,
    compounding: str | Compounding | None = None,
    frequency: Frequency | None = None,
) -> float:
    """Convert a discount factor into a zero rate at the given year fraction."""

    if time == 0.0:
        return 0.0
    if discount_factor <= 0.0:
        raise ValueError("Discount factors must be strictly positive")

    normalized_compounding = _normalize_compounding(compounding)
    normalized_frequency = _normalize_frequency(frequency)

    if normalized_compounding == Compounding.CONTINUOUS:
        return -log(discount_factor) / time
    if normalized_compounding == Compounding.SIMPLE:
        return (1.0 / discount_factor - 1.0) / time

    periods_per_year = _FREQUENCIES_PER_YEAR.get(normalized_frequency)
    if periods_per_year is None:
        raise ValueError(f"Unsupported frequency for compounded conversion: {normalized_frequency.value}")
    return periods_per_year * (discount_factor ** (-1.0 / (periods_per_year * time)) - 1.0)


def _build_discount_curve_inputs(reference_date: date, dates: Sequence[date], day_count: object) -> list[float]:
    if not dates:
        raise ValueError("At least one pillar date is required")

    times = [day_count.year_fraction(reference_date, pillar_date) for pillar_date in dates]
    if any(time <= 0.0 for time in times):
        raise ValueError("Pillar dates must be strictly after the reference date")
    if any(left >= right for left, right in zip(times, times[1:])):
        raise ValueError("Pillar dates must be strictly increasing")
    return times


class YieldTermStructure(ABC):
    """Base class for deterministic discount curves."""

    def __init__(self, reference_date: date, day_count: object) -> None:
        self.reference_date = reference_date
        self.day_count = day_count

    def time_from_reference(self, target_date: date) -> float:
        """Return the day-count year fraction from the reference date to the target date."""

        return self.day_count.year_fraction(self.reference_date, target_date)

    @abstractmethod
    def discount(self, target_date: date) -> float:
        """Return the discount factor for the given date."""

    def zero_rate(
        self,
        target_date: date,
        compounding: str | Compounding | None = None,
        frequency: Frequency | None = None,
    ) -> float:
        """Return the implied zero rate for the given date."""

        time = self.time_from_reference(target_date)
        return zero_rate_from_discount_factor(
            self.discount(target_date),
            time,
            compounding=compounding,
            frequency=frequency,
        )

    def forward_rate(
        self,
        start_date: date,
        end_date: date,
        compounding: str | Compounding | None = Compounding.SIMPLE,
        frequency: Frequency | None = None,
    ) -> float:
        """Return the forward rate implied between two dates."""

        accrual = self.day_count.year_fraction(start_date, end_date)
        if accrual <= 0.0:
            raise ValueError("Forward rate requires end_date after start_date")

        discount_ratio = self.discount(start_date) / self.discount(end_date)
        normalized_compounding = _normalize_compounding(compounding)
        normalized_frequency = _normalize_frequency(frequency)

        if normalized_compounding == Compounding.CONTINUOUS:
            return log(discount_ratio) / accrual
        if normalized_compounding == Compounding.SIMPLE:
            return (discount_ratio - 1.0) / accrual

        periods_per_year = _FREQUENCIES_PER_YEAR.get(normalized_frequency)
        if periods_per_year is None:
            raise ValueError(f"Unsupported frequency for compounded conversion: {normalized_frequency.value}")
        return periods_per_year * (discount_ratio ** (1.0 / (periods_per_year * accrual)) - 1.0)


class InterpolatedDiscountCurve(YieldTermStructure):
    """Shared implementation for direct curves that interpolate on zero rates."""

    def __init__(
        self,
        reference_date: date,
        dates: Sequence[date],
        discount_factors: Sequence[float],
        day_count: object,
        interpolation_objective: str = "zero_rate",
        interpolation_method: str = "linear",
    ) -> None:
        super().__init__(reference_date=reference_date, day_count=day_count)
        _validate_interpolation(interpolation_objective, interpolation_method)
        if len(dates) != len(discount_factors):
            raise ValueError("dates and discount_factors must have the same length")
        if any(discount_factor <= 0.0 for discount_factor in discount_factors):
            raise ValueError("Discount factors must be strictly positive")

        self.interpolation_objective = interpolation_objective
        self.interpolation_method = interpolation_method
        self._pillar_dates = list(dates)
        self._pillar_times = _build_discount_curve_inputs(reference_date, dates, day_count)
        self._discount_factors = list(discount_factors)
        self._pillar_zero_rates = [
            zero_rate_from_discount_factor(discount_factor, time, compounding=Compounding.CONTINUOUS)
            for time, discount_factor in zip(self._pillar_times, self._discount_factors)
        ]

    def _interpolated_zero_rate(self, target_time: float) -> float:
        if target_time <= 0.0:
            return 0.0

        index = bisect_left(self._pillar_times, target_time)
        if index == 0:
            return self._pillar_zero_rates[0]
        if index >= len(self._pillar_times):
            return self._pillar_zero_rates[-1]
        if self._pillar_times[index] == target_time:
            return self._pillar_zero_rates[index]

        left_time = self._pillar_times[index - 1]
        right_time = self._pillar_times[index]
        left_zero = self._pillar_zero_rates[index - 1]
        right_zero = self._pillar_zero_rates[index]
        weight = (target_time - left_time) / (right_time - left_time)
        return left_zero + weight * (right_zero - left_zero)

    def discount(self, target_date: date) -> float:
        """Return the discount factor using zero-rate linear interpolation."""

        target_time = self.time_from_reference(target_date)
        if target_time <= 0.0:
            return 1.0
        interpolated_zero = self._interpolated_zero_rate(target_time)
        return discount_factor_from_zero_rate(interpolated_zero, target_time, compounding=Compounding.CONTINUOUS)
from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import date
from typing import ClassVar


class InterestRateIndex(ABC):
    """Base class for index fixings and forecasting."""

    _histories: ClassVar[dict[str, dict[date, float]]] = {}

    def __init__(self, name: str, fixing_calendar: object, day_count: object, yield_curve: object | None = None) -> None:
        self.name = name
        self.fixing_calendar = fixing_calendar
        self.day_count = day_count
        self.yield_curve = yield_curve

    @classmethod
    def clear_histories(cls) -> None:
        """Clear all stored fixing histories across indexes."""

        cls._histories.clear()

    def add_fixing(self, fixing_date: date, fixing: float) -> None:
        """Store a historical fixing keyed by the index name."""

        self._histories.setdefault(self.name, {})[fixing_date] = fixing

    def has_historical_fixing(self, fixing_date: date) -> bool:
        """Return whether a fixing is stored for the given date."""

        return fixing_date in self._histories.get(self.name, {})

    def historical_fixing(self, fixing_date: date) -> float:
        """Return a stored historical fixing."""

        try:
            return self._histories[self.name][fixing_date]
        except KeyError as error:
            raise KeyError(f"No historical fixing stored for {self.name} on {fixing_date}") from error

    def fixing(self, fixing_date: date) -> float:
        """Return a historical fixing when available, otherwise forecast it."""

        if self.has_historical_fixing(fixing_date):
            return self.historical_fixing(fixing_date)
        return self.forecast_fixing(fixing_date)

    def is_valid_fixing_date(self, fixing_date: date) -> bool:
        """Return whether the given date is a valid fixing date for the index."""

        return self.fixing_calendar.is_business_day(fixing_date)

    @abstractmethod
    def forecast_fixing(self, fixing_date: date) -> float:
        """Forecast a fixing for a date without stored history."""

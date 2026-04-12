from __future__ import annotations

from dataclasses import dataclass

from dateutil.relativedelta import relativedelta

from qlpy.helpers.base import RateHelper
from qlpy.instruments.swap import VanillaSwap
from qlpy.time import BusinessDayConvention


@dataclass(frozen=True)
class SwapRateHelper(RateHelper):
    """Swap helper backed by vanilla par-swap repricing."""

    float_index: object
    fixed_leg_tenor: relativedelta
    fixed_day_count: object

    @property
    def start_date(self):
        """Return helper spot/start date."""

        return self.earliest_date

    @property
    def end_date(self):
        """Return helper maturity date."""

        return self.latest_date

    @classmethod
    def from_dates(
        cls,
        quote: float,
        start_date,
        end_date,
        float_index: object,
        fixed_leg_tenor: relativedelta,
        fixed_day_count: object,
    ) -> "SwapRateHelper":
        """Build a dated swap helper."""

        if start_date >= end_date:
            raise ValueError("SwapRateHelper requires start_date before end_date")

        return cls(
            quote=quote,
            earliest_date=start_date,
            latest_date=end_date,
            pillar_date=end_date,
            float_index=float_index,
            fixed_leg_tenor=fixed_leg_tenor,
            fixed_day_count=fixed_day_count,
        )

    def __init__(
        self,
        quote: float,
        reference_date=None,
        tenor: relativedelta | None = None,
        float_index: object | None = None,
        fixed_leg_tenor: relativedelta | None = None,
        fixed_day_count: object | None = None,
        earliest_date=None,
        latest_date=None,
        pillar_date=None,
    ) -> None:
        if float_index is None or fixed_leg_tenor is None or fixed_day_count is None:
            raise ValueError("SwapRateHelper requires float_index, fixed_leg_tenor, and fixed_day_count")

        if earliest_date is None or latest_date is None or pillar_date is None:
            if reference_date is None or tenor is None:
                raise ValueError("Tenor-based SwapRateHelper requires reference_date and tenor")

            fixing_reference_date = reference_date
            if not float_index.is_valid_fixing_date(reference_date):
                fixing_reference_date = float_index.fixing_calendar.adjust(
                    reference_date,
                    BusinessDayConvention.FOLLOWING,
                )

            start_date = float_index.value_date(fixing_reference_date)
            end_date = float_index.maturity_calendar.advance(
                start_date,
                tenor,
                float_index.business_day_convention,
                end_of_month=float_index.end_of_month,
            )
            earliest_date = start_date
            latest_date = end_date
            pillar_date = end_date

        if earliest_date >= latest_date:
            raise ValueError("SwapRateHelper requires earliest_date before latest_date")

        super().__init__(quote=quote, earliest_date=earliest_date, latest_date=latest_date, pillar_date=pillar_date)
        object.__setattr__(self, "float_index", float_index)
        object.__setattr__(self, "fixed_leg_tenor", fixed_leg_tenor)
        object.__setattr__(self, "fixed_day_count", fixed_day_count)

    def instrument(self, fixed_rate: float | None = None) -> VanillaSwap:
        """Return the underlying vanilla swap implied by this helper."""

        return VanillaSwap(
            start_date=self.start_date,
            maturity_date=self.end_date,
            notional=1.0,
            fixed_rate=self.quote if fixed_rate is None else fixed_rate,
            fixed_leg_tenor=self.fixed_leg_tenor,
            fixed_day_count=self.fixed_day_count,
            float_index=self.float_index,
            spread=0.0,
            pay_fixed=True,
        )

    def implied_quote(self, curve: object) -> float:
        """Return the par fixed rate implied by the given curve."""

        return self.instrument().fair_rate(discount_curve=curve, forward_curve=curve)

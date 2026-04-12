# Architecture Specification

## Scope

This document defines module-level API inventory and implementation sequencing for the first Python implementation phase described in requirements.md. It is intentionally implementation-oriented and keeps extension seams stable for future products, models, and volatility term structures.

## Layered Design

```mermaid
flowchart TD
  T[time + conventions + utils] --> C[curves]
  C --> I[indexes]
  I --> CF[cashflows]
  CF --> INS[instruments]
  C --> ENG[engines]
  INS --> ENG
  V[volatility providers] --> ENG
  C --> H
  I --> H
  INS --> H
  H --> PW[piecewise curve]
```

Rules:
1. No global settings singleton.
2. No observer graph.
3. No relinkable handles.
4. Dependencies are one-way by layer.
5. Prefer standard-library and scientific Python building blocks over custom utility layers when they fit the required semantics.

## Library Preference Rules

1. Prefer Python standard library for value objects, enums, typing, and non-financial utility logic.
2. Prefer NumPy for array-oriented numerical work.
3. Prefer SciPy for interpolation, optimization, and solver routines used by curves and calibration.
4. Use pandas only for optional market-data or reporting layers, not as a required dependency for core pricing kernels.
5. Introduce custom implementations only for domain-specific financial behavior that existing libraries do not express correctly.

## Package Structure

- qlpy/time
- qlpy/curves
- qlpy/indexes
- qlpy/cashflows
- qlpy/instruments
- qlpy/helpers
- qlpy/volatility
- qlpy/engines
- qlpy/analytics
- qlpy/results
- qlpy/utils
- tests

## Core Enumerations

Recommended enums in qlpy/time/enums.py:
1. BusinessDayConvention: FOLLOWING, MODIFIED_FOLLOWING, PRECEDING, MODIFIED_PRECEDING, UNADJUSTED
2. DateGenerationRule: FORWARD, BACKWARD
3. Frequency: NoFrequency, Once, Annual, Semiannual, Quarterly, Monthly
4. Compounding: Simple, Compounded, Continuous
5. VolatilityType: ShiftedLognormal, Normal
6. SwapType: Payer, Receiver
7. SettlementType: Physical, Cash
8. SettlementMethod: PhysicalOTC, PhysicalCleared, CollateralizedCashPrice, ParYieldCurve
9. PillarChoice: MaturityDate, LastRelevantDate, CustomDate

## Public Interfaces

### Time primitive strategy

1. datetime.date is used directly as the date primitive.
2. dateutil.relativedelta is used directly as the tenor primitive.
3. No custom date or period wrapper classes are maintained in the first implementation slice.

### qlpy/time/calendar.py

Classes:
1. Calendar
2. GermanyMarket
3. UKMarket
4. USMarket
5. JointCalendarRule

### qlpy/time/day_count.py

Classes:
1. SimpleDayCount
2. Actual360
3. Actual365Fixed
4. Thirty360
5. ActualActual

### qlpy/time/schedule.py

Classes:
1. Schedule

## Curves

### qlpy/curves/base.py

Classes:
1. YieldTermStructure

### qlpy/curves/flat_forward.py

Classes:
1. FlatForward

### qlpy/curves/discount_curve.py

Classes:
1. DiscountCurve

### qlpy/curves/zero_curve.py

Classes:
1. ZeroCurve

### qlpy/curves/piecewise_yield_curve.py

Classes:
1. PiecewiseYieldCurve

### Curve Interpolation Contract

1. Curves expose two constructor parameters for interpolation behavior:
- interpolation_objective
- interpolation_method
2. Phase 2 supports exactly one pair:
- interpolation_objective = "zero_rate"
- interpolation_method = "linear"
3. Unsupported objective values, method values, and objective-method combinations fail fast with deterministic ValueError messages.
4. Discount factors are the canonical internal representation for direct curves.
5. DiscountCurve and ZeroCurve share one centralized conversion path and dispatch seam so future objective-method pairs can be added without constructor signature changes.

## Indexes

### qlpy/indexes/base.py

Classes:
1. InterestRateIndex

### qlpy/indexes/ibor.py

Classes:
1. IborIndex

### qlpy/indexes/overnight.py

Classes:
1. OvernightIndex

### Index Behavioral Contracts (Phase 2)

1. Ibor index names must be canonicalized from tenor components to avoid fixing-history key collisions:
- month/year tenors normalize through total months,
- day tenors normalize through total days,
- mixed month/day tenors keep both components in the label.
2. Ibor forecast fixings are computed from discount-factor ratios using the index accrual basis (the index day count), not the curve day-count convention.
3. Overnight compounded accrual uses a stored historical fixing for any accrual date with a known fixing up to and including the evaluation date; otherwise it falls back to forecast fixing logic.

## Cashflows

### qlpy/cashflows/base.py

Classes:
1. CashFlow

### qlpy/cashflows/fixed.py

Classes:
1. FixedRateCoupon

### qlpy/cashflows/floating.py

Classes:
1. IborCoupon

### Floating Projection Contract (Phase 3)

1. `IborCoupon.forecast_rate(forward_curve=None, projection_mode="forward_curve")` supports projection modes:
- `"forward_curve"`
- `"index_fixing"`
2. When `forward_curve` is provided, default behavior uses `projection_mode="forward_curve"` and computes the projected rate from coupon accrual boundaries (`accrual_start`, `accrual_end`) using the index day count.
3. `projection_mode="index_fixing"` projects from index fixing-derived value/maturity dates.
4. When `forward_curve` is omitted, coupon forecasting falls back to index forecasting behavior.
5. Unsupported projection modes fail fast with deterministic `ValueError`.
6. Projection mode is propagated through:
- `IborLeg.npv(..., projection_mode=...)`
- `VanillaSwap.npv(..., projection_mode=...)`
- `VanillaSwap.fair_rate(..., projection_mode=...)`
- `VanillaSwap.fair_spread(..., projection_mode=...)`

### qlpy/cashflows/legs.py

Classes:
1. FixedLeg
2. IborLeg

## Instruments

### qlpy/instruments/base.py

Classes:
1. Instrument

### qlpy/instruments/swap.py

Classes:
1. VanillaSwap

### qlpy/instruments/capfloor.py

Classes:
1. CapFloor

### qlpy/instruments/swaption.py

Classes:
1. Swaption

## Helpers

### qlpy/helpers/base.py

Classes:
1. RateHelper

### qlpy/helpers/deposit.py

Classes:
1. DepositRateHelper

### qlpy/helpers/fra.py

Classes:
1. FraRateHelper

### qlpy/helpers/swap.py

Classes:
1. SwapRateHelper

## Volatility Providers

### qlpy/volatility/protocols.py

Classes:
1. OptionletVolatilityProvider
2. SwaptionVolatilityProvider

### qlpy/volatility/constant.py

Classes:
1. ConstantOptionletVolatility
2. ConstantSwaptionVolatility

## Engines

### qlpy/engines/base.py

Classes:
1. PricingEngine

### qlpy/engines/swap_discounting.py

Classes:
1. DiscountingSwapEngine

### qlpy/engines/capfloor_black.py

Classes:
1. BlackCapFloorEngine

### qlpy/engines/capfloor_bachelier.py

Classes:
1. BachelierCapFloorEngine

### qlpy/engines/swaption_black.py

Classes:
1. BlackSwaptionEngine

### qlpy/engines/swaption_bachelier.py

Classes:
1. BachelierSwaptionEngine

## Analytics

### qlpy/analytics/black.py

Functions:
1. black_formula
2. black_formula_forward_derivative

### qlpy/analytics/bachelier.py

Functions:
1. bachelier_formula
2. bachelier_forward_derivative

## Results

### qlpy/results/types.py

Classes:
1. PricingResult
2. BootstrapResult

## Document Boundaries

1. This file is the single source for static architecture and public API structure.
2. Requirements and acceptance criteria live in requirements.md.
3. Execution sequence, milestones, and test backlog live in plan.md.
4. Session handoff and progress history live in session_progress.md.

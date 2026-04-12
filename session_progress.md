# Session Progress Log

Purpose: append a concise entry after each session so future sessions can resume quickly.

Usage notes:
1. Add a new top-level section per session (date + focus).
2. Keep entries factual and brief: scope, changes, tests, open items, and next steps.
3. This file is a handoff log and does not replace requirements.md, architecture.md, or plan.md.

## Session: Phase 1 Completion

## Scope and goals
- Built a first-run QuantLib-to-Python time/rates slice with strict test-first workflow.
- Simplified implementation to native Python date/domain types where possible.
- Kept docs aligned with implementation (`requirements.md`, `architecture.md`, `plan.md`).

## Implemented components
- Time module foundation in `qlpy/time`:
  - `Calendar`
  - `Schedule`
  - Day count conventions (`SimpleDayCount`, `Actual360`, `Actual365Fixed`, `Thirty360`, `ActualActual`)
- Concrete calendars added in Phase 1:
  - Germany
  - JointCalendar
  - NullCalendar
  - TARGET
  - UnitedKingdom
  - UnitedStates
  - WeekendsOnly

## Key parity fixes completed
- UK substitution collision handling (Christmas/Boxing interactions) aligned to QuantLib behavior.
- US Settlement New-Year Saturday observation fixed.
- Additional US parity gaps fixed for GovernmentBond and NYSE New-Year behavior.
- NYSE historical special closure coverage included.

## Test and quality status
- Repeated red-green-refactor loops used for each high-risk fix.
- Full suite reached green at 40 passed.
- Public docstrings treated as blocking quality requirement and added across public `qlpy/time` classes/functions.
- Post-docstring validation remained green (40 passed).

## Current state snapshot
- Local Git repo initialized for this workspace.
- Tracking scope restricted to:
  - `qlpy/`
  - `tests/`
  - `.gitignore`
- remote configured https://github.com/ClackShen/QuantLib-Python

## Notes for continuation
- Preserve QuantLib parity checks for calendar edge cases before broadening feature scope.
- Keep test-first flow and explicit regression tests for holiday-rule changes.
- Continue enforcing public docstrings and guideline compliance as blocking quality gates.

## Session: Phase 2 Direct Curves and Indexes

## Scope and goals
- Implemented Phase 2 with strict tests-first workflow.
- Added direct curves and index abstractions needed for future helper pricing and bootstrapping phases.
- Preserved the Phase 1 time layer as the only dependency below the new curve/index slice.

## Implemented components
- Direct curves added in `qlpy/curves`:
  - `YieldTermStructure`
  - `FlatForward`
  - `DiscountCurve`
  - `ZeroCurve`
- Index layer added in `qlpy/indexes`:
  - `InterestRateIndex`
  - `IborIndex`
  - `OvernightIndex`
- Time enums/exports extended for rate-conversion support:
  - `Frequency`
  - `Compounding`
- `Calendar.advance_business_days()` added to support index spot/value/maturity calculations.

## Key parity and design details
- Discount factors are the canonical internal representation for direct curves.
- `DiscountCurve` and `ZeroCurve` share one centralized zero-rate interpolation and discount-conversion path.
- Phase 2 interpolation contract enforced with deterministic fast-fail errors:
  - default pair resolves to `("zero_rate", "linear")`
  - unsupported objectives, methods, and objective-method pairs raise `ValueError`
- Historical fixing storage is shared by index name, matching QuantLib-style observability semantics needed by the mapped tests.
- Ibor custom-calendar behavior aligned to QuantLib:
  - `value_date()` advances on the value calendar and adjusts on the maturity calendar
  - `fixing_date()` walks back on the value calendar and adjusts on the fixing calendar with preceding logic
- Overnight forecasting includes the holiday-evaluation-date behavior covered by the mapped SOFR-style test.

## Test and quality status
- Added new Phase 2 test modules:
  - `tests/curves/test_direct_curves.py`
  - `tests/indexes/test_ibor_index.py`
  - `tests/indexes/test_overnight_index.py`
- Added post-review regression coverage for:
  - canonical mixed-tenor naming and collision avoidance,
  - Ibor forecast accrual using index day count when curve day count differs,
  - same-day historical overnight fixing usage in compounded-rate calculation.
- New Phase 2 slice reached green at 16 passed.
- Full suite reached green at 56 passed.
- Post-review focused index tests: 9 passed.
- Post-review full suite: 59 passed.
- `get_errors` reported no workspace diagnostics after implementation.

## Notes for continuation
- Phase 3 can build helper pricing primitives on the new direct-curve and index layer without revisiting interpolation or fixing-history design.
- Keep direct-curve behavior deterministic and explicit; piecewise bootstrapping should reuse the existing discount-factor canonical representation.
- Preserve the custom-calendar Ibor tests when helper instruments start depending on spot/value/maturity logic.

## Session: Phase 3 Helper Pricing Primitives

## Scope and goals
- Implemented Phase 3 with tests-first workflow for swap pricing primitives and helper implied-quote logic.
- Added cashflow/instrument/helper modules required before piecewise bootstrapping.
- Preserved Phase 1/2 behavior and regression stability.

## Implemented components
- Cashflows in `qlpy/cashflows`:
  - `CashFlow`
  - `FixedRateCoupon`
  - `IborCoupon`
  - `FixedLeg`
  - `IborLeg`
- Instruments in `qlpy/instruments`:
  - `Instrument`
  - `VanillaSwap`
- Helpers in `qlpy/helpers`:
  - `RateHelper`
  - `DepositRateHelper`
  - `FraRateHelper`
  - `SwapRateHelper`

## Key parity and design details
- `VanillaSwap` supports fixed-leg/floating-leg PV, fair-rate, and fair-spread primitives.
- Floating projection contract is defined in `architecture.md` under "Floating Projection Contract (Phase 3)" and is the single source of truth for supported modes, defaults, and propagation semantics.
- Non-business `SwapRateHelper` reference dates are accepted and deterministically rolled to a valid fixing date.
- Dated helper constructors (`deposit`, `fra`, `swap`) now validate strictly increasing dates at construction time.

## Test and quality status
- Added new Phase 3 test modules:
  - `tests/instruments/test_vanilla_swap_primitives.py`
  - `tests/helpers/test_deposit_rate_helper.py`
  - `tests/helpers/test_fra_rate_helper.py`
  - `tests/helpers/test_swap_rate_helper.py`
- Added coverage for projection mode default/selection and invalid mode handling.
- Added coverage for non-business swap-helper reference dates and dated-helper date-order validation.
- Targeted Phase 3 suites reached green at 19 passed.
- Full suite reached green at 78 passed.

## Notes for continuation
- Phase 4 piecewise bootstrapping can reuse helper pillar metadata and implied-quote primitives from this phase.
- Keep projection mode implementation aligned with the architecture contract to avoid calibration drift across single-curve and dual-curve setups.


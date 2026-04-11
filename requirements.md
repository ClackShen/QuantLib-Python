## Requirements Summary

### User Requirements

1. Rewrite part of QuantLib C++ library into Python with design simplification, starting from a practical first-run subset rather than full parity.
2. Keep the first run focused on a working rates infrastructure with these products:
- Vanilla Ibor Swap
- Cap/Floor
- Swaption
3. Include core market and time infrastructure in first run:
- Calendar
- Schedule
- Conventions
- Index layer
- Yield term structure layer
4. Keep cash-settled swaptions in first scope.
5. Keep direct curve implementations in first scope:
- DiscountCurve
- ZeroCurve
- FlatForward
6. Add piecewise bootstrapping and RateHelper framework to first run.
7. Keep interfaces extendable for future expansion to:
- Instruments: FXForward, CMSSwap, FXOption, Bond, CDS
- Models and methods: short-rate models, JamshidianSwaptionEngine, Monte Carlo, finite-difference methods
8. Keep volatility interfaces flexible for future volatility term structures, including:
- Interpolated swaption volatility cube variants
- SABR swaption volatility cube variants

### Analysis Summary

1. QuantLib architecture has high-value financial abstractions mixed with C++ runtime complexity.
- Financial abstractions worth preserving: curve-index-instrument-engine separation, schedule and convention semantics, helper-driven calibration semantics.
- Runtime mechanics to avoid cloning in Python: Settings singleton, observer graph, relinkable handles, lazy invalidation lifecycle.
2. The selected first scope is feasible, but materially broader than a formula-only MVP because adding RateHelpers plus PiecewiseYieldCurve introduces calibration lifecycle concerns.
3. The right design compromise is:
- Keep thin, explicit interfaces for curves, helpers, instruments, engines, volatility providers.
- Avoid C++ template and notification machinery.
- Preserve financial behavior and extension seams.
4. Swaption cash settlement must be treated as first-class behavior in engine logic.
- Physical and collateralized-cash branches can share discounted annuity style logic.
- Par-yield cash settlement requires dedicated annuity computation and should be isolated behind settlement-specific logic.
5. Bootstrapping should be phased even inside first run.
- Initial helper set: DepositRateHelper, FraRateHelper, SwapRateHelper.
- Defer helper families not needed for first release: OIS helpers, futures helpers, bond helpers, FX swap helpers, experimental helpers.
6. Volatility architecture must be provider-based from day one.
- Engines should depend on stable volatility protocols, not concrete constant-vol classes.
- First run can use constant-vol implementations behind those protocols.
- Future cube/surface implementations should plug in without changing instrument constructors, engine signatures, or trade data models.

### Confirmed In-Scope For First Run

1. Time and conventions: native datetime.date and dateutil.relativedelta, frequency/conventions, selected calendars (Germany, JointCalendar, NullCalendar, TARGET, UnitedKingdom, UnitedStates, WeekendsOnly), day counters, schedule generation including stubs.
2. Curves: YieldTermStructure base plus FlatForward, DiscountCurve, ZeroCurve.
3. Calibration: RateHelper base plus Deposit/FRA/Swap helpers, and a first PiecewiseYieldCurve implementation.
4. Indexes: generic IborIndex and thin OvernightIndex abstraction for future growth.
5. Cashflows and instruments: fixed coupons, ibor coupons, VanillaSwap, Cap/Floor, European Swaption with cash-settled support.
6. Engines: DiscountingSwapEngine, Black and Bachelier engines for Cap/Floor and Swaption.
7. Curve setup: configurable single-curve and dual-curve usage.

### Explicitly Out Of Scope For First Run

1. OIS product implementation.
2. Non-core helper families beyond deposit/FRA/swap.
3. Builder DSL interfaces.
4. Short-rate models, Jamshidian engine implementation, Monte Carlo and finite-difference engines.
5. Additional product families (FX, bonds, CDS, CMS) as implementation scope, while still reserving extension points.

### Interface and Extension Principles

1. Keep engine contracts stable and minimal, with small request and result objects.
2. Keep volatility and curve dependencies injected through interfaces, not global state.
3. Keep helper APIs instrument-backed for impliedQuote consistency, but use native Python scalar inputs for market quotes in first run.
4. Keep piecewise curve implementation strict and deterministic first, then generalize interpolation and bootstrap strategies later.
5. Preserve backward-compatible extension seams so adding products/models/volatility structures does not require core refactoring.
6. Prefer existing Python ecosystem functionality over custom implementations where it fits the financial semantics and quality bar.

### Pythonic Reuse Policy

1. Use Python standard library first when it is sufficient, especially for dataclasses, enums, typing, datetime/date utilities, bisect, math, and itertools-style iteration.
2. Use NumPy for vectorized numerical operations and array handling instead of custom array math.
3. Use SciPy for interpolation, root-finding, optimization, and numerical helpers when its behavior fits the required financial conventions and determinism constraints.
4. Use pandas only where labeled time-series or tabular market-data handling materially improves clarity; do not force pandas into pricing kernels.
5. Do not reimplement generic utilities already provided well by Python, NumPy, SciPy, or pandas unless there is a finance-specific semantic mismatch, performance issue, or dependency-isolation reason.
6. Keep wrappers thin when using external libraries so QuantLib-style financial behavior remains explicit and testable.

### Validation Requirements

1. Behavioral parity checks against QuantLib for schedule conventions and stubs.
2. Curve parity checks for FlatForward, DiscountCurve, ZeroCurve.
3. Calibration parity checks where helper-implied quotes are repriced within tolerance on piecewise curves.
4. Product parity checks for swap fair rate/NPV, cap/floor values, and both physical and cash-settled swaption values under Black and Bachelier analytics.
5. Extensibility validation by swapping volatility providers through unchanged engine and instrument APIs.
6. Determinism validation with explicit valuation-date inputs and no hidden global runtime state.

## Document Boundaries

1. This file is the single source for problem statement, scope, constraints, and acceptance requirements.
2. Static module and API design live in architecture.md.
3. Execution sequencing and phase-by-phase test backlog live in plan.md.
4. Session handoff notes and progress history live in session_progress.md.

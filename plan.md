# Plan

## Objective

Build a standalone, extendable Python rates core from QuantLib concepts for:
- Vanilla Ibor Swap
- Cap/Floor
- Swaption (physical and cash-settled)

while preserving extension seams for future products, models, and methods.

## Inputs

1. Scope, constraints, and acceptance requirements are defined in requirements.md.
2. Static architecture and API contracts are defined in architecture.md.
3. This document owns execution sequencing, implementation backlog, and completion gates.

## Correct Build Order (Dependency-Aware)

### Phase 0: Skeleton and contracts
- Package tree
- Protocols/ABCs and shared types
- Import/dependency checks

### Phase 1: Time and conventions core
- Calendar, SimpleDayCount, and Schedule on top of datetime.date and relativedelta
- Convention and stub tests

### Phase 2: Direct curves and indexes
- YieldTermStructure, FlatForward, DiscountCurve, ZeroCurve
- InterestRateIndex, IborIndex, OvernightIndex
- Interpolation contract: interpolation_objective + interpolation_method constructor parameters
- Phase 2 supported pair only: interpolation_objective="zero_rate", interpolation_method="linear"
- Fast-fail for unsupported objective, method, or objective-method combinations

### Phase 3: Helper pricing primitives (before bootstrapping)
- Cashflow primitives used by helpers
- Swap fair-rate and PV primitives
- Deposit/FRA/Swap helper implied quote logic

### Phase 4: Piecewise bootstrapping
- PiecewiseYieldCurve calibration loop
- Helper ordering and duplicate pillar guards
- Repricing tolerances and diagnostics

### Phase 5: Product engines
- Discounting swap engine
- Black/Bachelier cap/floor and swaption engines
- Cash-settled swaption branch (including par-yield annuity path)

### Phase 6: Volatility provider pluggability
- Constant volatility providers
- Provider substitution tests (mock surface/cube)

### Phase 7: Integration and parity pack
- End-to-end parity tests
- Single-curve and dual-curve setups
- Determinism and regression stabilization

## Acceptance Gates

1. Helper pricing primitives validated on direct curves before bootstrapping starts.
2. Piecewise curve reprices helper set within tolerance.
3. Swaption physical and cash-settled branches both validated.
4. Volatility providers remain swappable with no engine/instrument API changes.
5. No hidden global state in valuation flow.

## Mandatory Execution Rule

1. Always write tests before implementation.
2. Every phase follows red-green-refactor:
- Red: add failing tests mapped to QuantLib C++ test-suite behavior.
- Green: implement minimum code to pass tests.
- Refactor: improve internals while preserving green test state.

## Phase-by-Phase Test-First Backlog

### Phase 1: Time and Conventions (tests first)

1. Create failing tests mapped from:
- quantlib/test-suite/schedule.cpp: testDailySchedule, testEomAdjustment, testDateConstructor, testFourWeeksTenor, testOnceFrequency, testTruncation
- quantlib/test-suite/businessdayconventions.cpp: testConventions
- quantlib/test-suite/calendars.cpp: testJointCalendars, testTARGET, testGermanyFrankfurt, testGermanyEurex, testGermanyXetra, testUKSettlement, testUSSettlement, testUSGovernmentBondMarket, testUSNewYorkStockExchange, testStartOfMonth, testEndOfMonth, testBusinessDaysBetween
- quantlib/test-suite/daycounters.cpp: testActualActual, testSimple, testThirty360_BondBasis, testThirty360_EurobondBasis, testThirty360_USA, testActualConsistency
2. Implement only enough Calendar, DayCount, and Schedule code (using datetime.date and relativedelta) to pass.

### Phase 1 Current Delta (implemented)

1. Phase 1 is complete.
2. Session-level implementation details are tracked in session_progress.md.

### Phase 2: Direct Curves and Indexes (tests first)

1. Create failing tests mapped from:
- quantlib/test-suite/indexes.cpp: testFixingHasHistoricalFixing, testTenorNormalization, testCustomIborIndex
- quantlib/test-suite/overnightindexedcoupon.cpp: testRateWhenTodayIsHoliday
2. Add direct-curve unit tests for discount, zero, and forward consistency used by index forecasting.
3. Add interpolation contract tests:
- default constructor behavior resolves to ("zero_rate", "linear")
- explicit ("zero_rate", "linear") works
- unsupported objective, unsupported method, and unsupported objective-method pair fail with deterministic ValueError messages
4. Keep discount factors as canonical internal representation and centralize conversion logic used by both DiscountCurve and ZeroCurve.
5. Implement curves and indexes to satisfy tests.

### Phase 3: Helper Pricing Primitives (tests first)

1. Create failing tests mapped from:
- quantlib/test-suite/swap.cpp: testFairRate, testFairSpread, testRateDependency, testSpreadDependency, testInArrears
2. Create failing helper tests mapped from:
- quantlib/test-suite/piecewiseyieldcurve.cpp: testSwapRateHelperLastRelevantDate, testSwapRateHelperSpotDate, testDepositForDates, testFraForDates, testDatedSwapHelpers
3. Implement swap pricing primitives and helper implied-quote logic.
4. Floating-coupon projection mode contract (supported modes, defaults, and propagation path) is finalized in architecture.md under "Floating Projection Contract (Phase 3)" and must be preserved by subsequent phases.

### Phase 4: Piecewise Bootstrapping (tests first)

1. Create failing bootstrap tests mapped from:
- quantlib/test-suite/piecewiseyieldcurve.cpp: testLogLinearDiscountConsistency, testLinearZeroConsistency
2. Implement piecewise calibration loop and diagnostics.

### Phase 5: Cap/Floor and Swaption Engines (tests first)

1. Create failing cap/floor tests mapped from:
- quantlib/test-suite/capfloor.cpp: testParity, testATMRate, testStrikeDependency, testImpliedVolatility, testOptionLetsDelta, testBachelierOptionLetsDelta
2. Create failing swaption tests mapped from:
- quantlib/test-suite/swaption.cpp: testStrikeDependency, testSpreadDependency, testCashSettledSwaptions, testImpliedVolatility, testSwaptionDeltaInBlackModel, testSwaptionDeltaInBachelierModel
3. Implement Black and Bachelier engines, including cash-settlement branch.

## Per-Phase Done Criteria

1. Mapped tests are green.
2. No skipped in-scope tests.
3. No regression in earlier phase suites.

## Deferred Phase 8: Torch Autodiff and Optimization

1. Keep this phase optional and post-MVP so first-run delivery remains focused.
2. Before coding this phase, confirm backend-neutral coverage from earlier phases is complete.

### Phase 8 Test-First Backlog

1. Add failing gradient tests for selected kernels:
- swap fair-rate objective gradients,
- cap/floor objective gradients,
- swaption objective gradients.
2. Add failing optimizer integration tests:
- helper-based curve calibration objective minimized by Torch optimizer adapter,
- convergence and reproducibility checks.
3. Add failing compatibility tests:
- NumPy backend and Torch backend return consistent values within tolerance.

### Phase 8 Implementation Steps

1. Add backend protocol and Torch backend implementation.
2. Add optional Torch optimizer adapter module.
3. Keep Torch dependency optional and isolated from baseline runtime path.

### Phase 8 Gate

1. Gradient checks pass versus finite differences.
2. Optimizer-based calibration converges on benchmark scenarios.
3. Existing non-Torch tests remain green with no public API changes.

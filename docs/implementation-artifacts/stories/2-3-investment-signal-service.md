# Story 2.3: Investment Signal Service

Status: done

## Story

As a **developer**,
I want a **service that generates investment signals based on compartments, yield, and anomaly scores**,
So that **users receive clear, actionable recommendations**.

## Acceptance Criteria

1. **AC1**: Given an LSOA with: compartment=S, transition_prob>0.3, yield>5%, anomaly<-10%, when I call `get_signal(lsoa_code)`, then it returns `"STRONG_BUY"` with reason explaining the signal
2. **AC2**: Given an LSOA with: compartment=S, moderate metrics, when I call `get_signal(lsoa_code)`, then it returns `"BUY"` with reason
3. **AC3**: Given an LSOA with: compartment=I (mid-cycle), when I call `get_signal(lsoa_code)`, then it returns `"HOLD"` with reason
4. **AC4**: Given an LSOA with: compartment=R (peaked), when I call `get_signal(lsoa_code)`, then it returns `"AVOID"` or `"SELL"` with reason
5. **AC5**: Given an LSOA with confidence < 0.5, when I call `get_signal(lsoa_code)`, then it returns `"FILTERED"` with reason "Low prediction confidence"
6. **AC6**: Given any signal response, when signal is returned, then it includes `signal` (enum) and `signal_reason` (string)

## Tasks / Subtasks

- [x] Task 1: Create SignalService class with signal generation logic (AC: #1-6)
  - [x] 1.1: Create `api/src/services/signal_service.py` with SignalService class
  - [x] 1.2: Implement `get_signal(lsoa_code)` method returning SignalResponse
  - [x] 1.3: Implement signal decision logic based on compartment, metrics, confidence
  - [x] 1.4: Generate human-readable signal_reason for each signal type

- [x] Task 2: Implement STRONG_BUY signal logic (AC: #1)
  - [x] 2.1: Check compartment=S, transition_prob>0.3, yield>5%, anomaly<-10%
  - [x] 2.2: Generate reason: "Undervalued by X%, Susceptible with Y% transition probability"

- [x] Task 3: Implement BUY signal logic (AC: #2)
  - [x] 3.1: Check compartment=S with moderate metrics (not meeting STRONG_BUY criteria)
  - [x] 3.2: Generate appropriate reason based on which metrics are favorable

- [x] Task 4: Implement HOLD signal logic (AC: #3)
  - [x] 4.1: Check compartment=I (mid-cycle gentrification)
  - [x] 4.2: Generate reason: "Active growth phase - hold for appreciation"

- [x] Task 5: Implement AVOID/SELL signal logic (AC: #4)
  - [x] 5.1: Check compartment=R (peaked/recovered)
  - [x] 5.2: Return SELL if anomaly_score > 10% (overvalued)
  - [x] 5.3: Return AVOID otherwise
  - [x] 5.4: Generate appropriate reasons

- [x] Task 6: Implement FILTERED signal logic (AC: #5)
  - [x] 6.1: Check confidence < 0.5 before other signal logic
  - [x] 6.2: Return FILTERED with reason "Low prediction confidence"

- [x] Task 7: Add DuckDB query for combined signal data (AC: #1-6)
  - [x] 7.1: Add `get_lsoa_signal_data()` query to `api/src/spatial/queries.py`
  - [x] 7.2: Return compartment, transition_prob, yield_pct, anomaly_score, confidence

- [x] Task 8: Create unit tests (AC: #1-6)
  - [x] 8.1: Test STRONG_BUY signal generation with all criteria met
  - [x] 8.2: Test BUY signal for Susceptible with moderate metrics
  - [x] 8.3: Test HOLD signal for Infected compartment
  - [x] 8.4: Test AVOID signal for Recovered compartment
  - [x] 8.5: Test SELL signal for overvalued Recovered
  - [x] 8.6: Test FILTERED signal for low confidence
  - [x] 8.7: Test signal_reason is always included

## Dev Notes

### Existing Implementation from Stories 2.1 and 2.2

**From Story 2.1 (Compartment Service):**
- `CompartmentService` with `get_compartment()`, `get_transition_probability()`
- `Compartment` type: Literal["S", "I", "R"]
- Exceptions: `LsoaNotFoundError`, `ServiceUnavailableError`

**From Story 2.2 (Metrics Service):**
- `MetricsService` with `get_yield()`, `get_anomaly_score()`, `is_undervalued()`
- `UNDERVALUATION_THRESHOLD = -10.0`

**From Story 2.1 Models:**
- `Signal` type: Literal["STRONG_BUY", "BUY", "HOLD", "AVOID", "SELL", "FILTERED"]
- `SignalResponse` Pydantic model with signal and signal_reason fields

### Signal Decision Matrix

| Compartment | Confidence | Conditions | Signal |
|-------------|------------|------------|--------|
| Any | < 0.5 | - | FILTERED |
| S | >= 0.5 | trans_prob>0.3, yield>5%, anomaly<-10% | STRONG_BUY |
| S | >= 0.5 | Other favorable conditions | BUY |
| I | >= 0.5 | - | HOLD |
| R | >= 0.5 | anomaly_score > 10% | SELL |
| R | >= 0.5 | anomaly_score <= 10% | AVOID |

### Technical Requirements

**Signal Thresholds:**
```python
CONFIDENCE_THRESHOLD = 0.5
STRONG_BUY_TRANSITION_PROB = 0.3
STRONG_BUY_YIELD = 5.0
STRONG_BUY_ANOMALY = -10.0  # Same as UNDERVALUATION_THRESHOLD
OVERVALUATION_THRESHOLD = 10.0
```

**Service Interface:**
```python
class SignalService:
    def __init__(self, duckdb_client: DuckDBClient) -> None: ...
    def get_signal(self, lsoa_code: str) -> SignalResponse: ...
    def _generate_reason(self, signal: Signal, data: dict) -> str: ...
```

**Note:** This service is pure business logic that queries all required data in one call, rather than depending on other services. This keeps the dependency graph simple.

### Architecture Compliance

- **Location**: `api/src/services/signal_service.py` [Source: docs/planning-artifacts/architecture.md#Project-Structure]
- **Test Location**: `api/src/services/signal_service.test.py` (co-located)
- **Query Location**: Add to `api/src/spatial/queries.py`
- **Models**: Use existing `SignalResponse` from `api/src/models/market.py`
- **Naming**: snake_case for Python

### References

- [Source: docs/planning-artifacts/prd.md#Functional-Requirements] FR9
- [Source: docs/planning-artifacts/epics.md#Story-2.3] Full acceptance criteria

## Dev Agent Record

### Agent Model Used

Claude Opus 4.5 (claude-opus-4-5-20251101)

### Debug Log References

N/A

### Completion Notes List

- Created SignalService class implementing full investment signal decision logic
- Implemented get_signal() method that queries all data in one call for efficiency
- Signal decision priority: FILTERED (low confidence) → Compartment-based signals
- STRONG_BUY requires ALL criteria: S compartment, transition_prob>0.3, yield>5%, anomaly<-10%
- BUY for S compartment with any favorable metrics not meeting STRONG_BUY
- HOLD for I compartment (active growth phase)
- SELL for R compartment with anomaly>10% (overvalued)
- AVOID for R compartment otherwise
- Human-readable signal_reason generated for each signal explaining the decision
- Added get_lsoa_signal_data() query combining all required fields in one call
- Created 28 comprehensive tests covering all signal types and edge cases
- Edge case: confidence=0.5 is NOT filtered (only < 0.5)
- Edge case: unknown compartment defaults to AVOID

### File List

- `api/src/services/signal_service.py` (created) - SignalService with investment signal generation
- `api/src/services/signal_service.test.py` (created) - 28 unit tests for signal service
- `api/src/spatial/queries.py` (modified) - Added get_lsoa_signal_data() query function

## Senior Developer Review (AI)

**Reviewer:** Senior Developer (Adversarial Review)
**Date:** 2026-02-01
**Outcome:** APPROVED with fixes applied

### Issues Found and Fixed

1. **No Input Validation (HIGH)** - Added LSOA code format validation using `validate_lsoa_code()` from `validation.py`

2. **HOLD Reason Shows Confusing 0% (HIGH)** - Fixed the HOLD signal reason message. Changed from `"Active growth phase (Infected) - hold for appreciation, {transition_prob:.0%} already transitioned"` to `"Active growth phase (Infected) - hold for appreciation"` since transition_prob for Infected compartments is always 0, which was semantically confusing

3. **Inconsistent Default Message (MEDIUM)** - Changed the fallback message from generic `"Signal generated based on market conditions"` to more specific `f"Investment signal: {signal}"`

4. **Extracted `generate_signal_reason()` as Module Function** - Made the reason generation function a module-level function so it can be reused by LsoaService (eliminating code duplication in Story 2.4)

### Code Quality Improvements

- Shared `generate_signal_reason()` function ensures consistent signal reasons across services
- Input validation at service boundary
- Clear, unambiguous signal reason messages

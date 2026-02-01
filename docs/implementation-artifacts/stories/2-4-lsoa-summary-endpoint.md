# Story 2.4: LSOA Summary Endpoint

Status: done

## Story

As an **API consumer**,
I want a **/lsoa/{code} endpoint that returns all metrics for an LSOA**,
So that **I can get comprehensive market intelligence in one call**.

## Acceptance Criteria

1. **AC1**: Given a valid LSOA code, when I GET `/lsoa/E01000001`, then I receive HTTP 200 with complete LSOA summary including predicted_price, confidence_interval, confidence, compartment, transition_prob, yield_pct, anomaly_score, signal, and signal_reason
2. **AC2**: Given an invalid LSOA code, when I GET `/lsoa/INVALID`, then I receive HTTP 404 with `{"error": "LSOA not found", "code": "LSOA_NOT_FOUND"}`
3. **AC3**: Given a valid LSOA request, when the response is served, then response time is < 500ms (NFR2)
4. **AC4**: Given the DuckDB client is unavailable, when I GET `/lsoa/{code}`, then I receive HTTP 503 Service Unavailable
5. **AC5**: Given any successful response, when data is returned, then all fields match the LsoaSummaryResponse schema

## Tasks / Subtasks

- [x] Task 1: Create LSOA router with GET endpoint (AC: #1, #5)
  - [x] 1.1: Create `api/src/api/lsoa_router.py` with `/lsoa/{code}` GET endpoint
  - [x] 1.2: Wire up DuckDB client via FastAPI dependency injection
  - [x] 1.3: Return LsoaSummaryResponse on success
  - [x] 1.4: Include lsoa_router in routes.py under API prefix

- [x] Task 2: Create LsoaService for data aggregation (AC: #1, #5)
  - [x] 2.1: Create `api/src/services/lsoa_service.py` with LsoaService class
  - [x] 2.2: Implement `get_summary(lsoa_code)` method returning LsoaSummaryResponse
  - [x] 2.3: Query all LSOA data in single DuckDB call

- [x] Task 3: Implement error handling (AC: #2, #4)
  - [x] 3.1: Handle LsoaNotFoundError → return 404 with structured error
  - [x] 3.2: Handle ServiceUnavailableError → return 503
  - [x] 3.3: Return structured error responses using existing error schema

- [x] Task 4: Add DuckDB query for complete LSOA data (AC: #1, #3)
  - [x] 4.1: Add `get_lsoa_full_summary()` query to `api/src/spatial/queries.py`
  - [x] 4.2: Return all fields needed for LsoaSummaryResponse in one query

- [x] Task 5: Add logging and observability (AC: #3)
  - [x] 5.1: Log LSOA requests with code (no PII)
  - [x] 5.2: Log response timing for performance monitoring
  - [x] 5.3: Log errors with context

- [x] Task 6: Create unit and integration tests (AC: #1-5)
  - [x] 6.1: Test successful LSOA summary retrieval with valid code
  - [x] 6.2: Test 404 error for invalid LSOA code
  - [x] 6.3: Test 503 error when DuckDB unavailable
  - [x] 6.4: Test response time < 500ms
  - [x] 6.5: Test response matches LsoaSummaryResponse schema
  - [x] 6.6: Test all fields are present in response

## Dev Notes

### Existing Implementation from Previous Stories

**From Story 2.1-2.3 (Services):**
- `CompartmentService` - compartment, transition_prob
- `MetricsService` - yield_pct, anomaly_score
- `SignalService` - signal, signal_reason
- All use same exceptions: `LsoaNotFoundError`, `ServiceUnavailableError`

**From Story 2.1 (Models):**
- `LsoaSummaryResponse` Pydantic model already created in `api/src/models/market.py`

**From Story 1.5 (Predict Endpoint):**
- Router pattern with dependency injection
- Error handling with HTTPException
- Logging pattern with timing

### Technical Requirements

**Response Schema** (already exists in `api/src/models/market.py`):
```python
class LsoaSummaryResponse(BaseModel):
    lsoa_code: str
    predicted_price: float
    confidence_interval: tuple[float, float]
    confidence: float
    compartment: Compartment  # "S", "I", "R"
    transition_prob: float
    yield_pct: float
    anomaly_score: float
    signal: Signal  # "STRONG_BUY", "BUY", "HOLD", "AVOID", "SELL", "FILTERED"
    signal_reason: str
```

**Error Codes:**
| Scenario | HTTP Status | Code |
|----------|-------------|------|
| LSOA not found | 404 | LSOA_NOT_FOUND |
| DuckDB unavailable | 503 | SERVICE_UNAVAILABLE |

### Architecture Compliance

- **Router Location**: `api/src/api/lsoa_router.py` [Source: docs/planning-artifacts/architecture.md#Project-Structure]
- **Service Location**: `api/src/services/lsoa_service.py`
- **Test Location**: Co-located (`*.test.py`)
- **API Prefix**: Include under `/api` prefix via api_router
- **Naming**: snake_case for Python, snake_case for JSON response fields

### Performance Requirements

- Response time < 500ms (NFR2)
- Single DuckDB query for all data (no service composition overhead)
- Pre-computed data in GeoParquet enables fast retrieval

### Signal Generation Note

The signal and signal_reason should be generated using the same logic as SignalService, but since all data is pre-computed in GeoParquet (including signal), we can query it directly rather than computing it on-the-fly.

If signal is NOT pre-computed in GeoParquet, the LsoaService should use SignalService internally to generate it.

### References

- [Source: docs/planning-artifacts/prd.md#Functional-Requirements] FR18
- [Source: docs/planning-artifacts/architecture.md#API-Boundaries] `/lsoa/{code}` endpoint
- [Source: docs/planning-artifacts/epics.md#Story-2.4] Full acceptance criteria

## Dev Agent Record

### Agent Model Used

Claude Opus 4.5 (claude-opus-4-5-20251101)

### Debug Log References

N/A - No debug issues encountered during implementation.

### Completion Notes List

- Created LsoaService with get_summary() method that retrieves all LSOA data in single DuckDB query
- LsoaService generates signal_reason dynamically based on signal type and metrics
- Created lsoa_router with GET /lsoa/{code} endpoint returning LsoaSummaryResponse
- Router handles LsoaNotFoundError (404), ServiceUnavailableError (503), and generic exceptions (500)
- Added get_lsoa_full_summary() query function to spatial/queries.py
- Comprehensive logging with timing for performance monitoring
- All tests pass including performance test (<500ms response time)

### File List

- `api/src/services/lsoa_service.py` (created) - LsoaService class for LSOA data aggregation
- `api/src/services/lsoa_service.test.py` (created) - Unit tests for LsoaService
- `api/src/api/lsoa_router.py` (created) - GET /lsoa/{code} endpoint router
- `api/src/api/lsoa_router.test.py` (created) - Integration tests for LSOA endpoint
- `api/src/api/routes.py` (modified) - Added lsoa_router to api_router
- `api/src/spatial/queries.py` (modified) - Added get_lsoa_full_summary() query

## Senior Developer Review (AI)

**Reviewer:** Senior Developer (Adversarial Review)
**Date:** 2026-02-01
**Outcome:** APPROVED with fixes applied

### Issues Found and Fixed

1. **Code Duplication - Signal Reason Generation (HIGH)** - Removed duplicate `_generate_signal_reason()` method. Now imports and uses the shared `generate_signal_reason()` function from `signal_service.py`, ensuring signal reasons are consistent across LsoaService and SignalService

2. **No Input Validation (HIGH)** - Added LSOA code format validation in both router and service using `validate_lsoa_code()` from `validation.py`

3. **Missing 400 Error Handler in Router (MEDIUM)** - Added `ValidationError` exception handler in router that returns HTTP 400 with `INVALID_INPUT` error code

4. **Missing 500 Error Test (MEDIUM)** - Added test for unexpected exception returning 500 Internal Server Error

5. **Unused Import in market.py (LOW)** - Removed unused `Optional` import from `api/src/models/market.py`

### Additional Tests Added

- `test_unexpected_exception_returns_500` - Tests 500 error handling
- `test_invalid_lsoa_format_returns_400` - Tests input validation
- `test_400_error_has_correct_structure` - Tests error response structure
- `test_accepts_lowercase_lsoa_code` - Tests case normalization
- `test_rejects_too_short_code` / `test_rejects_too_long_code` / `test_rejects_missing_prefix` - Tests validation edge cases

### Code Quality Improvements

- Single source of truth for signal reason generation
- Input validation at API boundary with proper HTTP 400 response
- Comprehensive error handling with distinct codes for each error type
- Complete test coverage for all error scenarios

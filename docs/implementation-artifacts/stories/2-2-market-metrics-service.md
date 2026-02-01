# Story 2.2: Market Metrics Service

Status: done

## Story

As a **developer**,
I want a **service that calculates yield estimates and anomaly scores for LSOAs**,
So that **users can assess investment potential quantitatively**.

## Acceptance Criteria

1. **AC1**: Given an LSOA code, when I call `get_yield(lsoa_code)`, then it returns the estimated rental yield as a percentage (e.g., 5.8)
2. **AC2**: Given an LSOA code, when I call `get_anomaly_score(lsoa_code)`, then it returns the deviation between actual and predicted prices as a percentage (negative = undervalued)
3. **AC3**: Given an LSOA with anomaly_score < -10%, when the score is displayed, then it indicates the area is potentially undervalued
4. **AC4**: Given metrics data is pre-computed in GeoParquet, when the service queries for metrics, then response time is < 100ms
5. **AC5**: Given an invalid LSOA code, when I call any metrics method, then it raises a `LsoaNotFoundError`
6. **AC6**: Given the DuckDB client is unavailable, when I call any service method, then it raises a `ServiceUnavailableError`

## Tasks / Subtasks

- [x] Task 1: Create MetricsService class with DuckDB integration (AC: #1, #2, #4, #5, #6)
  - [x] 1.1: Create `api/src/services/metrics_service.py` with MetricsService class
  - [x] 1.2: Implement `get_yield(lsoa_code)` method returning float percentage
  - [x] 1.3: Implement `get_anomaly_score(lsoa_code)` method returning float percentage
  - [x] 1.4: Handle LsoaNotFoundError when LSOA code doesn't exist
  - [x] 1.5: Handle ServiceUnavailableError when DuckDB client is None

- [x] Task 2: Implement combined metrics retrieval (AC: #1, #2, #3)
  - [x] 2.1: Implement `get_metrics(lsoa_code)` method returning MarketMetricsResponse
  - [x] 2.2: Implement `is_undervalued(lsoa_code)` helper method (anomaly_score < -10%)
  - [x] 2.3: Add undervaluation threshold as configurable constant

- [x] Task 3: Add DuckDB query functions (AC: #1, #2, #4)
  - [x] 3.1: Add `get_lsoa_metrics()` query function to `api/src/spatial/queries.py`
  - [x] 3.2: Ensure query returns yield_pct, anomaly_score fields

- [x] Task 4: Create unit and integration tests (AC: #1-6)
  - [x] 4.1: Test get_yield returns valid percentage value
  - [x] 4.2: Test get_anomaly_score returns float percentage (can be negative)
  - [x] 4.3: Test is_undervalued returns True when anomaly_score < -10%
  - [x] 4.4: Test response time < 100ms with mock data
  - [x] 4.5: Test LsoaNotFoundError for invalid LSOA code
  - [x] 4.6: Test ServiceUnavailableError when DuckDB unavailable

## Dev Notes

### Existing Implementation from Story 2.1

**From Story 2.1 (Compartment Service):**
- `CompartmentService` class pattern in `api/src/services/compartment_service.py`
- `LsoaNotFoundError`, `ServiceUnavailableError` in `api/src/services/exceptions.py`
- `MarketMetricsResponse` Pydantic model already created in `api/src/models/market.py`
- `get_lsoa_compartment()` query pattern in `api/src/spatial/queries.py`

### Technical Requirements

**Yield Calculation:**
- Pre-computed rental yield estimate as percentage
- Stored in GeoParquet as `yield_pct` column
- Typical London yields: 3-8%

**Anomaly Score:**
- Measures deviation between actual prices and model predictions
- Negative values indicate undervaluation (actual < predicted)
- Positive values indicate overvaluation (actual > predicted)
- Stored as percentage in `anomaly_score` column

**Undervaluation Threshold:**
```python
UNDERVALUATION_THRESHOLD = -10.0  # Percentage
```

**Service Interface:**
```python
class MetricsService:
    def __init__(self, duckdb_client: DuckDBClient) -> None: ...
    def get_yield(self, lsoa_code: str) -> float: ...
    def get_anomaly_score(self, lsoa_code: str) -> float: ...
    def get_metrics(self, lsoa_code: str) -> MarketMetricsResponse: ...
    def is_undervalued(self, lsoa_code: str) -> bool: ...
```

**Expected GeoParquet Schema:**
- `lsoa_code`: str - LSOA identifier
- `yield_pct`: float - Rental yield percentage
- `anomaly_score`: float - Price deviation percentage

### Architecture Compliance

- **Location**: `api/src/services/metrics_service.py` [Source: docs/planning-artifacts/architecture.md#Project-Structure]
- **Test Location**: `api/src/services/metrics_service.test.py` (co-located)
- **Query Location**: Add to `api/src/spatial/queries.py`
- **Models**: Use existing `MarketMetricsResponse` from `api/src/models/market.py`
- **Naming**: snake_case for Python, snake_case for JSON response fields

### Performance Requirements

- Response time < 100ms (AC4)
- Uses pre-computed data from GeoParquet (no real-time computation)
- DuckDB queries are fast via indexed Parquet files

### References

- [Source: docs/planning-artifacts/prd.md#Functional-Requirements] FR8, FR10
- [Source: docs/planning-artifacts/architecture.md#Data-Architecture] GeoParquet data flow
- [Source: docs/planning-artifacts/epics.md#Story-2.2] Full acceptance criteria

## Dev Agent Record

### Agent Model Used

Claude Opus 4.5 (claude-opus-4-5-20251101)

### Debug Log References

N/A

### Completion Notes List

- Created MetricsService class following same pattern as CompartmentService
- Implemented get_yield(), get_anomaly_score(), get_metrics(), and is_undervalued() methods
- Reused existing LsoaNotFoundError and ServiceUnavailableError from Story 2.1
- Used existing MarketMetricsResponse Pydantic model from Story 2.1
- Added get_lsoa_metrics() query function to queries.py for optimized metrics lookups
- Created 20 unit tests covering all acceptance criteria including performance and edge cases
- UNDERVALUATION_THRESHOLD constant set to -10.0% for is_undervalued() check
- Anomaly score interpretation: negative = undervalued, positive = overvalued

### File List

- `api/src/services/metrics_service.py` (created) - MetricsService class with yield and anomaly methods
- `api/src/services/metrics_service.test.py` (created) - 20 unit tests for metrics service
- `api/src/spatial/queries.py` (modified) - Added get_lsoa_metrics() query function

## Senior Developer Review (AI)

**Reviewer:** Senior Developer (Adversarial Review)
**Date:** 2026-02-01
**Outcome:** APPROVED with fixes applied

### Issues Found and Fixed

1. **DRY Violation (HIGH)** - Refactored to use `_fetch_metrics_data()` internal method to eliminate duplicate code across `get_yield()`, `get_anomaly_score()`, and `get_metrics()`

2. **No Input Validation (HIGH)** - Added LSOA code format validation using `validate_lsoa_code()` from `validation.py`

3. **Redundant DB Query in `is_undervalued()` (HIGH)** - Modified `is_undervalued()` to accept optional pre-fetched `anomaly_score` parameter to avoid redundant database queries when used in combination with other methods

4. **No Bounds Checking on Yield (MEDIUM)** - Added `MIN_YIELD_PCT` (0.0) and `MAX_YIELD_PCT` (20.0) constants with warning logging for out-of-bounds values

### Code Quality Improvements

- Single database query per public method call
- Optional parameter on `is_undervalued()` enables efficient composition
- Yield sanity bounds provide data quality monitoring

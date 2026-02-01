# Story 2.1: SIR Compartment Classification Service

Status: done

## Story

As a **developer**,
I want a **service that classifies LSOAs into SIR compartments and calculates transition probabilities**,
So that **the platform can identify where areas are in the gentrification cycle**.

## Acceptance Criteria

1. **AC1**: Given an LSOA code, when I call `get_compartment(lsoa_code)`, then it returns one of: `"S"` (Susceptible), `"I"` (Infected), `"R"` (Recovered)
2. **AC2**: Given an LSOA in the Susceptible compartment, when I call `get_transition_probability(lsoa_code)`, then it returns the S→I probability as a float between 0 and 1
3. **AC3**: Given an LSOA in the Infected or Recovered compartment, when I call `get_transition_probability(lsoa_code)`, then it returns 0.0 (already transitioned)
4. **AC4**: Given compartment data is pre-computed in GeoParquet, when the service queries for compartment, then response time is < 100ms
5. **AC5**: Given an invalid LSOA code, when I call `get_compartment(lsoa_code)`, then it raises a `LsoaNotFoundError`
6. **AC6**: Given the DuckDB client is unavailable, when I call any service method, then it raises a `ServiceUnavailableError`

## Tasks / Subtasks

- [x] Task 1: Create CompartmentService class with DuckDB integration (AC: #1, #4, #5, #6)
  - [x] 1.1: Create `api/src/services/compartment_service.py` with CompartmentService class
  - [x] 1.2: Implement `get_compartment(lsoa_code)` method returning Literal["S", "I", "R"]
  - [x] 1.3: Add DuckDB query for compartment lookup from GeoParquet
  - [x] 1.4: Handle LsoaNotFoundError when LSOA code doesn't exist
  - [x] 1.5: Handle ServiceUnavailableError when DuckDB client is None

- [x] Task 2: Implement transition probability calculation (AC: #2, #3)
  - [x] 2.1: Implement `get_transition_probability(lsoa_code)` method
  - [x] 2.2: Return transition_prob from GeoParquet for Susceptible LSOAs
  - [x] 2.3: Return 0.0 for Infected or Recovered LSOAs

- [x] Task 3: Add Pydantic models and custom exceptions (AC: #5, #6)
  - [x] 3.1: Create `api/src/models/market.py` with Compartment type and response models
  - [x] 3.2: Create `api/src/services/exceptions.py` with LsoaNotFoundError, ServiceUnavailableError
  - [x] 3.3: Add CompartmentResponse Pydantic model

- [x] Task 4: Add DuckDB query functions (AC: #1, #4)
  - [x] 4.1: Add `get_lsoa_compartment()` query function to `api/src/spatial/queries.py`
  - [x] 4.2: Ensure query returns compartment, transition_prob fields

- [x] Task 5: Create unit and integration tests (AC: #1-6)
  - [x] 5.1: Test get_compartment returns valid compartment values
  - [x] 5.2: Test get_transition_probability returns float 0-1 for Susceptible
  - [x] 5.3: Test get_transition_probability returns 0.0 for Infected/Recovered
  - [x] 5.4: Test response time < 100ms with mock data
  - [x] 5.5: Test LsoaNotFoundError for invalid LSOA code
  - [x] 5.6: Test ServiceUnavailableError when DuckDB unavailable

## Dev Notes

### Existing Implementation from Previous Stories

**From Story 1.2 (Spatial Data Layer):**
- `DuckDBClient` class in `api/src/spatial/duckdb_client.py` with `query()` method
- `queries.py` with spatial query patterns using GeoParquet
- London bounds validation in `boundaries.py`

**From Story 1.5 (Predict Endpoint):**
- Pattern for dependency injection via `get_duckdb(request)` in `main.py`
- Error handling pattern with HTTPException and structured error responses
- Logging pattern with Loguru context

### SIR Compartment Model Background

The SIR (Susceptible-Infected-Recovered) model is borrowed from epidemiology to model gentrification dynamics:
- **Susceptible (S)**: Areas not yet experiencing significant price growth but showing early indicators
- **Infected (I)**: Areas currently experiencing rapid price growth (active gentrification)
- **Recovered (R)**: Areas where growth has peaked and stabilized (fully gentrified)

### Technical Requirements

**Compartment Type:**
```python
from typing import Literal

Compartment = Literal["S", "I", "R"]
```

**Expected GeoParquet Schema:**
The pre-computed predictions GeoParquet should include:
- `lsoa_code`: str - LSOA identifier
- `compartment`: str - One of "S", "I", "R"
- `transition_prob`: float - S→I probability (0-1), 0 for I/R

**Service Interface:**
```python
class CompartmentService:
    def __init__(self, duckdb_client: DuckDBClient) -> None: ...
    def get_compartment(self, lsoa_code: str) -> Compartment: ...
    def get_transition_probability(self, lsoa_code: str) -> float: ...
    def get_compartment_data(self, lsoa_code: str) -> CompartmentResponse: ...
```

**Error Codes:**
| Scenario | Exception | HTTP Status (when used in endpoint) |
|----------|-----------|-------------------------------------|
| LSOA code not found | LsoaNotFoundError | 404 |
| DuckDB client unavailable | ServiceUnavailableError | 503 |

### Architecture Compliance

- **Location**: `api/src/services/compartment_service.py` [Source: docs/planning-artifacts/architecture.md#Project-Structure]
- **Test Location**: `api/src/services/compartment_service.test.py` (co-located)
- **Query Location**: Add to `api/src/spatial/queries.py`
- **Models Location**: `api/src/models/market.py` (new file for Epic 2 models)
- **Naming**: snake_case for Python, snake_case for JSON response fields

### Performance Requirements

- Response time < 100ms (AC4)
- Uses pre-computed data from GeoParquet (no real-time computation)
- DuckDB spatial queries are fast via indexed Parquet files

### References

- [Source: docs/planning-artifacts/prd.md#Functional-Requirements] FR6, FR7, FR11
- [Source: docs/planning-artifacts/architecture.md#Data-Architecture] GeoParquet data flow
- [Source: docs/planning-artifacts/epics.md#Story-2.1] Full acceptance criteria

## Dev Agent Record

### Agent Model Used

Claude Opus 4.5 (claude-opus-4-5-20251101)

### Debug Log References

N/A

### Completion Notes List

- Created CompartmentService class with full SIR compartment classification functionality
- Implemented get_compartment(), get_transition_probability(), and get_compartment_data() methods
- Created custom exceptions LsoaNotFoundError and ServiceUnavailableError in dedicated exceptions module
- Created comprehensive Pydantic models for Epic 2 market data (Compartment, CompartmentResponse, MarketMetricsResponse, SignalResponse, LsoaSummaryResponse)
- Added get_lsoa_compartment() query function to queries.py for optimized compartment lookups
- Created 22 unit tests covering all acceptance criteria including performance tests
- Service enforces 0.0 transition probability for I/R compartments regardless of stored data
- Invalid compartment values in data default to "R" (safest assumption)

### File List

- `api/src/services/compartment_service.py` (created) - CompartmentService class with SIR classification
- `api/src/services/compartment_service.test.py` (created) - 22 unit tests for compartment service
- `api/src/services/exceptions.py` (created) - Custom exceptions for service layer
- `api/src/services/validation.py` (created) - Input validation utilities
- `api/src/services/validation.test.py` (created) - Tests for validation utilities
- `api/src/models/market.py` (created) - Pydantic models for Epic 2 market intelligence data
- `api/src/spatial/queries.py` (modified) - Added get_lsoa_compartment() query function

## Senior Developer Review (AI)

**Reviewer:** Senior Developer (Adversarial Review)
**Date:** 2026-02-01
**Outcome:** APPROVED with fixes applied

### Issues Found and Fixed

1. **DRY Violation (HIGH)** - Refactored to use `_fetch_compartment_data()` internal method to eliminate duplicate code across `get_compartment()`, `get_transition_probability()`, and `get_compartment_data()`

2. **No Input Validation (HIGH)** - Added LSOA code format validation using new `validation.py` module with `validate_lsoa_code()` function

3. **Inconsistent Logging (MEDIUM)** - Standardized logging levels to use `logger.debug` for all methods

4. **Magic String (LOW)** - Added `DEFAULT_COMPARTMENT` constant for the "R" fallback value

### Code Quality Improvements

- Single database query per public method call (was 1 query per method, now shared via `_fetch_compartment_data()`)
- Input validation prevents invalid LSOA codes from reaching the database
- Consistent error handling and logging patterns

# Story 1.4: Health Check Endpoint

Status: review

## Story

As an **API consumer**,
I want a **/health endpoint that reports service status**,
so that **I can monitor if the API is operational**.

## Acceptance Criteria

1. **AC1**: Given the API is running and model is loaded, when I GET `/health`, then I receive HTTP 200 with `{"status": "healthy", "model_loaded": true}`
2. **AC2**: Given the API is running but model failed to load, when I GET `/health`, then I receive HTTP 200 with `{"status": "degraded", "model_loaded": false}`
3. **AC3**: Given the API is running, when I GET `/health`, then response time is < 100ms
4. **AC4**: Health endpoint should be at the root level (`/health`), not under API prefix

## Tasks / Subtasks

- [x] Task 1: Refactor health endpoint to dedicated router (AC: #1, #2, #4)
  - [x] 1.1: Create `api/src/api/health_router.py` with health endpoint
  - [x] 1.2: Define Pydantic response model for health response
  - [x] 1.3: Move health endpoint logic from `main.py` to router
  - [x] 1.4: Include router at root level (not under `/api/v1` prefix)
  - [x] 1.5: Update `main.py` to import and include health router

- [x] Task 2: Add Redis health check (AC: #1, #2)
  - [x] 2.1: Add Redis connection status to health response
  - [x] 2.2: Include Redis in degraded status determination
  - [x] 2.3: Handle Redis unavailability gracefully

- [x] Task 3: Ensure performance requirements (AC: #3)
  - [x] 3.1: Verify health checks are non-blocking
  - [x] 3.2: Add async Redis ping with timeout
  - [x] 3.3: Ensure DuckDB health check is fast

- [x] Task 4: Create unit tests (AC: #1, #2, #3)
  - [x] 4.1: Test healthy status when all services up
  - [x] 4.2: Test degraded status when model not loaded
  - [x] 4.3: Test degraded status when DuckDB unhealthy
  - [x] 4.4: Test degraded status when Redis unavailable
  - [x] 4.5: Test unhealthy status when all services down
  - [x] 4.6: Test response time < 100ms

## Dev Notes

### Existing Implementation

The health endpoint already exists in `api/src/main.py` (lines 91-112) from Story 1.3 work. It currently:
- Returns status: "healthy", "degraded", or "unhealthy"
- Checks `model_loaded` status via ModelLoader
- Checks `duckdb_healthy` status via DuckDBClient
- Returns HTTP 200 in all cases

**What needs to change:**
1. Move from `main.py` to dedicated `api/src/api/health_router.py` per Architecture spec
2. Add Redis health check for complete service status
3. Ensure response matches acceptance criteria format
4. Add Pydantic response model for type safety

### Technical Requirements

**Response Schema** (from Architecture spec):
```python
class HealthResponse(BaseModel):
    status: Literal["healthy", "degraded", "unhealthy"]
    model_loaded: bool
    duckdb_healthy: bool
    redis_connected: bool
```

**Status Logic:**
| Model | DuckDB | Redis | Status |
|-------|--------|-------|--------|
| True  | True   | True  | healthy |
| True  | True   | False | degraded |
| True  | False  | True  | degraded |
| False | True   | True  | degraded |
| False | False  | False | unhealthy |
| Any combo with at least one True | degraded |

### Architecture Compliance

- **Location**: `api/src/api/health_router.py` [Source: docs/planning-artifacts/architecture.md#Project-Structure]
- **Test Location**: `api/src/api/health_router.test.py` (co-located)
- **Naming**: snake_case for Python, snake_case for JSON response fields
- **Logging**: Use Loguru with context

### Project Structure Notes

**Files to create:**
- `api/src/api/health_router.py` - Health endpoint implementation
- `api/src/api/health_router.test.py` - Unit tests

**Files to modify:**
- `api/src/main.py` - Remove inline health endpoint, import health router

### Dependencies

No new dependencies - uses existing:
- FastAPI (routing)
- Pydantic (response model)
- Loguru (logging)
- Redis client (from `src.core.redis`)

### Previous Story Intelligence

From Story 1.3:
- `get_model_loader()` and `get_predictor()` dependency functions already exist in main.py
- `get_duckdb()` dependency function exists
- DuckDBClient has `is_healthy()` method
- ModelLoader has `is_loaded()` method

From Story 1.2:
- DuckDB client singleton pattern established
- `is_healthy()` executes a simple query to verify connection

### Performance Notes

Health checks must complete in < 100ms (NFR requirement). Ensure:
- Redis ping has timeout (default: 50ms)
- DuckDB is_healthy() is a simple query
- ModelLoader.is_loaded() is just a boolean check
- No blocking operations

### References

- [Source: docs/planning-artifacts/prd.md#API-Access] FR20: External consumers can check service availability via `/health` endpoint
- [Source: docs/planning-artifacts/architecture.md#API-Boundaries] `/health` entry point at `api/health_router.py`
- [Source: docs/planning-artifacts/architecture.md#Performance] NFR: /health should be < 100ms
- [Source: docs/planning-artifacts/epics.md#Story-1.4] Full acceptance criteria

## Dev Agent Record

### Agent Model Used

Claude Opus 4.5 (claude-opus-4-5-20251101)

### Debug Log References

None

### Completion Notes List

- Created `api/src/api/health_router.py` with:
  - `HealthResponse` Pydantic model with status, model_loaded, duckdb_healthy, redis_connected fields
  - `determine_status()` function implementing status logic (healthy/degraded/unhealthy)
  - `check_redis_health()` async function with 50ms timeout
  - `/health` GET endpoint returning HealthResponse
- Refactored `api/src/main.py`:
  - Imported health_router
  - Included health router at root level (no prefix) before api_router
  - Removed inline health endpoint (was lines 91-112)
- Created comprehensive unit tests in `api/src/api/health_router.test.py`:
  - 4 tests for HealthResponse model validation
  - 8 tests for determine_status() logic
  - 4 tests for check_redis_health() async function
  - 10 tests for /health endpoint integration
  - Total: 26 tests covering all acceptance criteria

### File List

- `api/src/api/health_router.py` (created)
- `api/src/api/health_router.test.py` (created)
- `api/src/main.py` (modified)

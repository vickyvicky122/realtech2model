# Story 1.5: Predict Endpoint

Status: done

## Story

As an **API consumer**,
I want a **/predict endpoint that accepts coordinates and features and returns a property valuation**,
so that **I can get predictions for any London location**.

## Acceptance Criteria

1. **AC1**: Given valid coordinates and property features, when I POST to `/predict` with `{"lng": -0.1276, "lat": 51.5074, "features": {...}}`, then I receive HTTP 200 with prediction response including predicted_price, confidence_interval, confidence, and lsoa_code
2. **AC2**: Given coordinates outside London bounds, when I POST to `/predict`, then I receive HTTP 400 with `{"error": "Coordinates outside London", "code": "INVALID_COORDINATES"}`
3. **AC3**: Given missing required fields, when I POST to `/predict`, then I receive HTTP 422 with validation error details
4. **AC4**: Given a valid prediction request, when the prediction is served, then response time is < 2 seconds (NFR1)
5. **AC5**: Given any /predict response, when confidence interval is returned, then it always includes both lower and upper bounds (FR28)
6. **AC6**: Given model is not loaded, when I POST to `/predict`, then I receive HTTP 503 Service Unavailable

## Tasks / Subtasks

- [x] Task 1: Create predict router with POST endpoint (AC: #1, #5)
  - [x] 1.1: Create `api/src/api/predict_router.py` with `/predict` POST endpoint
  - [x] 1.2: Wire up Predictor service via FastAPI dependency injection
  - [x] 1.3: Transform PredictionResult to PredictionResponse
  - [x] 1.4: Include predict router in main.py under API prefix

- [x] Task 2: Implement error handling (AC: #2, #3, #6)
  - [x] 2.1: Handle ValueError from Predictor for invalid coordinates (return 400)
  - [x] 2.2: Handle RuntimeError from Predictor when model not loaded (return 503)
  - [x] 2.3: Let FastAPI handle Pydantic validation errors (422)
  - [x] 2.4: Return structured error responses using PredictionError schema

- [x] Task 3: Add LSOA lookup integration (AC: #1)
  - [x] 3.1: Query DuckDB for LSOA code based on coordinates
  - [x] 3.2: Include LSOA code in prediction response
  - [x] 3.3: Handle case when LSOA lookup fails gracefully (return null)

- [x] Task 4: Add logging and observability (AC: #4)
  - [x] 4.1: Log prediction requests with coordinates (no PII)
  - [x] 4.2: Log prediction timing for performance monitoring
  - [x] 4.3: Log errors with context

- [x] Task 5: Create unit and integration tests (AC: #1-6)
  - [x] 5.1: Test successful prediction with valid request
  - [x] 5.2: Test 400 error for coordinates outside London
  - [x] 5.3: Test 422 error for missing/invalid fields
  - [x] 5.4: Test 503 error when model not loaded
  - [x] 5.5: Test response includes confidence interval bounds
  - [x] 5.6: Test response time < 2 seconds
  - [x] 5.7: Test LSOA code included in response

## Dev Notes

### Existing Implementation from Previous Stories

**From Story 1.3 (ML Model Loading & Prediction Service):**
- `Predictor` class in `api/src/ml/predictor.py` with `predict(lng, lat, features, lsoa_code)` method
- `PredictionResult` dataclass with predicted_price, confidence_interval, confidence, lsoa_code
- `ModelLoader` class with `is_loaded()`, `get_model()` methods
- Raises `ValueError` for coordinates outside London bounds
- Raises `RuntimeError` if model not loaded

**From Story 1.3 (Pydantic Schemas):**
- `PredictionRequest` - lng, lat, features (PropertyFeatures)
- `PredictionResponse` - predicted_price, confidence_interval, confidence, lsoa_code
- `PredictionError` - error, code, details
- `PropertyFeatures` - property_type, bedrooms, bathrooms, floor_area_sqm

**From main.py:**
- `get_predictor(request)` dependency function returns Predictor or None
- `get_duckdb(request)` dependency function returns DuckDBClient or None
- Predictor stored in `app.state.predictor`

### Technical Requirements

**Request Schema** (already exists in `api/src/models/prediction.py`):
```python
class PredictionRequest(BaseModel):
    lng: float = Field(..., ge=-0.51, le=0.33)
    lat: float = Field(..., ge=51.28, le=51.69)
    features: PropertyFeatures
```

**Response Schema** (already exists):
```python
class PredictionResponse(BaseModel):
    predicted_price: float
    confidence_interval: tuple[float, float]
    confidence: float
    lsoa_code: Optional[str]
```

**Error Codes:**
| Scenario | HTTP Status | Code |
|----------|-------------|------|
| Coordinates outside London | 400 | INVALID_COORDINATES |
| Missing/invalid fields | 422 | VALIDATION_ERROR |
| Model not loaded | 503 | SERVICE_UNAVAILABLE |

### Architecture Compliance

- **Location**: `api/src/api/predict_router.py` [Source: docs/planning-artifacts/architecture.md#Project-Structure]
- **Test Location**: `api/src/api/predict_router.test.py` (co-located)
- **API Prefix**: Include under `/api/v1` prefix via api_router
- **Naming**: snake_case for Python, snake_case for JSON response fields
- **Coordinates**: GeoJSON convention [lng, lat] - already enforced in schemas

### LSOA Lookup

DuckDB spatial query to find LSOA containing a point:
```sql
SELECT lsoa_code
FROM lsoa_boundaries
WHERE ST_Contains(geometry, ST_Point(?, ?))
LIMIT 1
```

If no LSOA found (edge case at boundaries), return null for lsoa_code.

### Performance Requirements

- Response time < 2 seconds (NFR1)
- Model prediction is the main bottleneck
- LSOA lookup should be fast via spatial index

### Previous Story Intelligence

From Story 1.4:
- Health router pattern established
- Dependency injection via `Request` object pattern
- Router included at root level vs under api_router

From Story 1.2:
- DuckDBClient has `query()` method returning DataFrame
- Spatial queries use `spatial` extension

### References

- [Source: docs/planning-artifacts/prd.md#Functional-Requirements] FR1, FR2, FR3, FR4, FR5, FR17, FR28
- [Source: docs/planning-artifacts/architecture.md#API-Boundaries] `/predict` entry point
- [Source: docs/planning-artifacts/architecture.md#Error-Response-Schema] Standard error format
- [Source: docs/planning-artifacts/epics.md#Story-1.5] Full acceptance criteria

## Dev Agent Record

### Agent Model Used

Claude Opus 4.5 (claude-opus-4-5-20251101)

### Debug Log References

N/A

### Completion Notes List

- Created predict_router.py with POST /predict endpoint using FastAPI dependency injection pattern
- Implemented full error handling: 400 for invalid coordinates, 422 for validation errors (via Pydantic), 503 for model not loaded
- Integrated LSOA lookup using existing get_lsoa_by_coordinates query function with graceful fallback to null
- Added comprehensive logging with timing for performance monitoring
- Created 30 unit tests covering all acceptance criteria including boundary validation
- Wired router into api_router in routes.py under /api prefix

### Code Review Fixes (2026-02-01)

- **H1 Fixed**: Removed duplicate get_predictor/get_duckdb functions, now imports from main.py
- **H2 Fixed**: Added Literal type validation for property_type (detached, semi-detached, terraced, flat)
- **H3 Fixed**: Added path validation in queries.py to prevent SQL injection via file paths
- **H4 Fixed**: Added test for 500 Internal Server Error case
- **M1 Fixed**: Standardized type hints to use `| None` style
- **M3 Fixed**: Extracted error messages to constants (ERROR_*, CODE_*)
- Added tests for property_type validation (invalid type rejected, all valid types accepted)

### File List

- `api/src/api/predict_router.py` (created) - Predict endpoint router with POST /predict
- `api/src/api/predict_router.test.py` (created) - 30 unit tests for predict endpoint
- `api/src/api/routes.py` (modified) - Added predict_router inclusion
- `api/src/models/prediction.py` (modified) - Added PropertyType Literal validation
- `api/src/spatial/queries.py` (modified) - Added _validate_path for SQL injection prevention

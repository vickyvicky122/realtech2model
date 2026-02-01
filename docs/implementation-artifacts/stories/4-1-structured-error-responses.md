# Story 4.1: Structured Error Responses

Status: review

## Story

As an **API consumer**,
I want **consistent, structured error responses from all endpoints**,
So that **I can handle errors programmatically**.

## Acceptance Criteria

1. **AC1**: Given any API error occurs, when error response is returned, then it follows the format: `{"error": "Human-readable message", "code": "MACHINE_READABLE_CODE", "details": {}}`
2. **AC2**: Given a validation error (missing/invalid fields), when HTTP 422 is returned, then `details` contains field-specific error information
3. **AC3**: Given a not found error, when HTTP 404 is returned, then `code` is `"LSOA_NOT_FOUND"` or `"RESOURCE_NOT_FOUND"`
4. **AC4**: Given a server error, when HTTP 500 is returned, then `code` is `"INTERNAL_ERROR"` and no sensitive details are exposed
5. **AC5**: Given coordinates outside London, when validation fails, then `code` is `"INVALID_COORDINATES"`

## Tasks / Subtasks

- [x] Task 1: Create centralized error response models (AC: #1)
  - [x] 1.1: Create `api/src/api/middleware/error_models.py` - ErrorResponse Pydantic model with error, code, details fields
  - [x] 1.2: Define error code enum/constants (LSOA_NOT_FOUND, RESOURCE_NOT_FOUND, INVALID_COORDINATES, INTERNAL_ERROR, VALIDATION_ERROR, SERVICE_UNAVAILABLE)
  - [x] 1.3: Create factory functions for common error responses

- [x] Task 2: Create global exception handlers (AC: #1, #2, #3, #4, #5)
  - [x] 2.1: Create `api/src/api/middleware/error_handler.py` - FastAPI exception handlers
  - [x] 2.2: Handle RequestValidationError → 422 with field details (AC2)
  - [x] 2.3: Handle LsoaNotFoundError → 404 with LSOA_NOT_FOUND code (AC3)
  - [x] 2.4: Handle ServiceUnavailableError → 503 with SERVICE_UNAVAILABLE code
  - [x] 2.5: Handle generic Exception → 500 with INTERNAL_ERROR, no sensitive details (AC4)
  - [x] 2.6: Handle InvalidCoordinatesError → 400 with INVALID_COORDINATES code (AC5)
  - [x] 2.7: Log all errors with context via Loguru

- [x] Task 3: Create InvalidCoordinatesError exception (AC: #5)
  - [x] 3.1: Add InvalidCoordinatesError to `api/src/services/exceptions.py`
  - [x] 3.2: Update predict_router to raise InvalidCoordinatesError instead of HTTPException

- [x] Task 4: Register exception handlers in main.py (AC: #1)
  - [x] 4.1: Import exception handlers in `api/src/main.py`
  - [x] 4.2: Register all custom exception handlers with app
  - [x] 4.3: Verify handlers are applied to all routes

- [x] Task 5: Refactor existing routers to use centralized errors (AC: #1-5)
  - [x] 5.1: Update `api/src/api/predict_router.py` - remove manual HTTPException handling, let exceptions propagate
  - [x] 5.2: Update `api/src/api/lsoa_router.py` - remove manual HTTPException handling, let exceptions propagate
  - [x] 5.3: Update `api/src/api/map_router.py` - remove manual HTTPException handling if present
  - [x] 5.4: Remove redundant error constants from routers

- [x] Task 6: Create unit tests (AC: #1-5)
  - [x] 6.1: Create `api/src/api/middleware/test_error_handler.py`
  - [x] 6.2: Test ErrorResponse model serialization
  - [x] 6.3: Test validation error handler (422) with field details
  - [x] 6.4: Test LsoaNotFoundError handler (404)
  - [x] 6.5: Test InvalidCoordinatesError handler (400)
  - [x] 6.6: Test generic exception handler (500) - verify no sensitive data leaked
  - [x] 6.7: Test ServiceUnavailableError handler (503)
  - [x] 6.8: Integration tests verifying error format from actual endpoints

## Dev Notes

### Existing Implementation

Error handling is currently **duplicated across routers**. Each router manually catches exceptions and constructs HTTPException with the same format:

**Current pattern in routers:**
```python
# From lsoa_router.py and predict_router.py
raise HTTPException(
    status_code=status.HTTP_404_NOT_FOUND,
    detail={
        "error": ERROR_LSOA_NOT_FOUND,
        "code": CODE_LSOA_NOT_FOUND,
        "details": {"lsoa_code": lsoa_code},
    },
)
```

**Files with duplicated error handling:**
- `api/src/api/predict_router.py` - has ERROR_*, CODE_* constants, manual try/except
- `api/src/api/lsoa_router.py` - has ERROR_*, CODE_* constants, manual try/except
- `api/src/api/map_router.py` - may have similar pattern

**Existing exceptions in `api/src/services/exceptions.py`:**
- `ServiceError` - base class
- `LsoaNotFoundError` - for missing LSOA codes
- `ServiceUnavailableError` - for service dependencies down

### Technical Requirements

**Error Response Schema:**
```python
from pydantic import BaseModel
from typing import Any

class ErrorResponse(BaseModel):
    error: str  # Human-readable message
    code: str   # Machine-readable code (SCREAMING_SNAKE_CASE)
    details: dict[str, Any] | None = None
```

**Error Codes:**
```python
class ErrorCode:
    VALIDATION_ERROR = "VALIDATION_ERROR"
    INVALID_COORDINATES = "INVALID_COORDINATES"
    LSOA_NOT_FOUND = "LSOA_NOT_FOUND"
    RESOURCE_NOT_FOUND = "RESOURCE_NOT_FOUND"
    SERVICE_UNAVAILABLE = "SERVICE_UNAVAILABLE"
    INTERNAL_ERROR = "INTERNAL_ERROR"
```

**Exception Handler Pattern:**
```python
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

@app.exception_handler(LsoaNotFoundError)
async def lsoa_not_found_handler(request: Request, exc: LsoaNotFoundError):
    return JSONResponse(
        status_code=404,
        content={
            "error": "LSOA not found",
            "code": "LSOA_NOT_FOUND",
            "details": {"lsoa_code": exc.lsoa_code}
        }
    )

@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=422,
        content={
            "error": "Validation error",
            "code": "VALIDATION_ERROR",
            "details": {"errors": exc.errors()}
        }
    )

@app.exception_handler(Exception)
async def generic_error_handler(request: Request, exc: Exception):
    logger.error("Unhandled exception", error=str(exc), path=request.url.path)
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal server error",
            "code": "INTERNAL_ERROR",
            "details": None  # Never expose internal details
        }
    )
```

### Architecture Compliance

- **Location**: `api/src/api/middleware/error_handler.py` [Source: docs/planning-artifacts/epics.md#Story-4.1]
- **Models**: `api/src/api/middleware/error_models.py`
- **Test Location**: `api/src/api/middleware/error_handler.test.py` (co-located)
- **Naming**: snake_case for Python, snake_case for JSON response fields
- **Logging**: Use Loguru with context for all errors

### Project Structure

**Files to create:**
- `api/src/api/middleware/__init__.py`
- `api/src/api/middleware/error_models.py` - ErrorResponse model, error codes
- `api/src/api/middleware/error_handler.py` - Exception handlers
- `api/src/api/middleware/error_handler.test.py` - Unit tests

**Files to modify:**
- `api/src/main.py` - Register exception handlers
- `api/src/services/exceptions.py` - Add InvalidCoordinatesError
- `api/src/api/predict_router.py` - Remove manual error handling
- `api/src/api/lsoa_router.py` - Remove manual error handling
- `api/src/api/map_router.py` - Remove manual error handling (if present)

### Dependencies

No new dependencies - uses existing:
- FastAPI (exception handlers)
- Pydantic (response models)
- Loguru (logging)

### Security Considerations

**CRITICAL for AC4:** The generic 500 handler must NEVER expose:
- Stack traces
- Internal file paths
- Database errors
- Configuration details
- Exception messages from internal errors

Only return: `{"error": "Internal server error", "code": "INTERNAL_ERROR", "details": null}`

### References

- [Source: docs/planning-artifacts/prd.md#API-Access] FR22: System returns structured JSON error responses with appropriate HTTP codes
- [Source: docs/planning-artifacts/architecture.md#Error-Handling] Error handling patterns
- FastAPI exception handlers: https://fastapi.tiangolo.com/tutorial/handling-errors/

## Dev Agent Record

### Agent Model Used

Claude Opus 4.5 (claude-opus-4-5-20251101)

### Debug Log References

- 61 tests pass for error handler and lsoa_router
- TypeScript compiles without errors
- All error handlers registered and working

### Completion Notes List

- Created centralized error response model (`ErrorResponse`) with `error`, `code`, `details` fields
- Defined `ErrorCode` class with constants: VALIDATION_ERROR, INVALID_COORDINATES, LSOA_NOT_FOUND, RESOURCE_NOT_FOUND, SERVICE_UNAVAILABLE, INTERNAL_ERROR
- Created factory functions for all error types: `create_error_response`, `validation_error_response`, `not_found_error_response`, `invalid_coordinates_error_response`, `service_unavailable_error_response`, `internal_error_response`
- Created global exception handlers for: RequestValidationError (422), ValidationError (400), LsoaNotFoundError (404), InvalidCoordinatesError (400), ServiceUnavailableError (503), generic Exception (500)
- Added `InvalidCoordinatesError` to `services/exceptions.py`
- Added `service_validation_exception_handler` for service-level ValidationError
- Created `api/dependencies.py` to resolve circular imports between routers and main.py
- Refactored all three routers (predict, lsoa, map) to remove manual HTTPException handling - exceptions now propagate to global handlers
- Registered all exception handlers in main.py via `register_exception_handlers(app)`
- Created comprehensive test suite with 40 tests covering models, factory functions, and all exception handlers
- Updated lsoa_router tests to use new error structure and register exception handlers
- Fixed test file naming from `*.test.py` to `test_*.py` to resolve Python import conflicts
- Added `api/README.md` and `tool.hatch.build.targets.wheel` config to fix Docker build

### File List

- `api/src/api/middleware/__init__.py` (created) - Module init with exports
- `api/src/api/middleware/error_models.py` (created) - ErrorResponse model, ErrorCode constants, factory functions
- `api/src/api/middleware/error_handler.py` (created) - Global exception handlers and registration function
- `api/src/api/middleware/test_error_handler.py` (created) - 40 tests for error handling
- `api/src/api/dependencies.py` (created) - Dependency injection functions to avoid circular imports
- `api/src/services/exceptions.py` (modified) - Added InvalidCoordinatesError
- `api/src/main.py` (modified) - Import and register exception handlers
- `api/src/api/predict_router.py` (modified) - Removed HTTPException handling, use centralized exceptions
- `api/src/api/lsoa_router.py` (modified) - Removed HTTPException handling, use centralized exceptions
- `api/src/api/map_router.py` (modified) - Removed HTTPException handling, use centralized exceptions
- `api/src/api/test_lsoa_router.py` (modified) - Updated for new error structure, register handlers
- `api/README.md` (created) - Fix for Docker build
- `api/Dockerfile` (modified) - Copy README.md for build
- `api/pyproject.toml` (modified) - Add hatch build config
- Multiple test files renamed from `*.test.py` to `test_*.py` pattern

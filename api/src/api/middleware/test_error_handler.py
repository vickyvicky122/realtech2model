"""Tests for centralized error handling middleware."""

import pytest
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.testclient import TestClient
from pydantic import BaseModel, ValidationError as PydanticValidationError

from src.api.middleware.error_handler import (
    generic_exception_handler,
    invalid_coordinates_exception_handler,
    lsoa_not_found_exception_handler,
    register_exception_handlers,
    service_unavailable_exception_handler,
    service_validation_exception_handler,
    validation_exception_handler,
)
from src.services.validation import ValidationError as ServiceValidationError
from src.api.middleware.error_models import (
    ErrorCode,
    ErrorResponse,
    create_error_response,
    internal_error_response,
    invalid_coordinates_error_response,
    not_found_error_response,
    service_unavailable_error_response,
    validation_error_response,
)
from src.services.exceptions import (
    InvalidCoordinatesError,
    LsoaNotFoundError,
    ServiceUnavailableError,
)


# ============================================================================
# ErrorResponse Model Tests
# ============================================================================


class TestErrorResponse:
    """Tests for ErrorResponse Pydantic model."""

    def test_creates_error_response_with_all_fields(self):
        """ErrorResponse should accept all fields."""
        response = ErrorResponse(
            error="Test error",
            code="TEST_ERROR",
            details={"key": "value"},
        )
        assert response.error == "Test error"
        assert response.code == "TEST_ERROR"
        assert response.details == {"key": "value"}

    def test_creates_error_response_without_details(self):
        """ErrorResponse should allow None details."""
        response = ErrorResponse(
            error="Test error",
            code="TEST_ERROR",
            details=None,
        )
        assert response.details is None

    def test_creates_error_response_with_default_details(self):
        """ErrorResponse should default details to None."""
        response = ErrorResponse(
            error="Test error",
            code="TEST_ERROR",
        )
        assert response.details is None

    def test_error_response_serializes_to_dict(self):
        """ErrorResponse should serialize correctly."""
        response = ErrorResponse(
            error="Test error",
            code="TEST_ERROR",
            details={"field": "value"},
        )
        data = response.model_dump()
        assert data == {
            "error": "Test error",
            "code": "TEST_ERROR",
            "details": {"field": "value"},
        }


# ============================================================================
# Error Code Constants Tests
# ============================================================================


class TestErrorCode:
    """Tests for ErrorCode constants."""

    def test_validation_error_code(self):
        """VALIDATION_ERROR should be defined."""
        assert ErrorCode.VALIDATION_ERROR == "VALIDATION_ERROR"

    def test_invalid_coordinates_code(self):
        """INVALID_COORDINATES should be defined."""
        assert ErrorCode.INVALID_COORDINATES == "INVALID_COORDINATES"

    def test_lsoa_not_found_code(self):
        """LSOA_NOT_FOUND should be defined."""
        assert ErrorCode.LSOA_NOT_FOUND == "LSOA_NOT_FOUND"

    def test_resource_not_found_code(self):
        """RESOURCE_NOT_FOUND should be defined."""
        assert ErrorCode.RESOURCE_NOT_FOUND == "RESOURCE_NOT_FOUND"

    def test_service_unavailable_code(self):
        """SERVICE_UNAVAILABLE should be defined."""
        assert ErrorCode.SERVICE_UNAVAILABLE == "SERVICE_UNAVAILABLE"

    def test_internal_error_code(self):
        """INTERNAL_ERROR should be defined."""
        assert ErrorCode.INTERNAL_ERROR == "INTERNAL_ERROR"


# ============================================================================
# Factory Function Tests
# ============================================================================


class TestCreateErrorResponse:
    """Tests for create_error_response factory function."""

    def test_creates_response_dict(self):
        """Should create dict matching ErrorResponse schema."""
        result = create_error_response(
            error="Test error",
            code="TEST_CODE",
            details={"key": "value"},
        )
        assert result == {
            "error": "Test error",
            "code": "TEST_CODE",
            "details": {"key": "value"},
        }

    def test_creates_response_without_details(self):
        """Should handle None details."""
        result = create_error_response(
            error="Test error",
            code="TEST_CODE",
            details=None,
        )
        assert result["details"] is None


class TestValidationErrorResponse:
    """Tests for validation_error_response factory."""

    def test_creates_validation_error(self):
        """Should create 422 error response."""
        errors = [{"field": "body.name", "message": "required"}]
        result = validation_error_response(errors)
        assert result["error"] == "Validation error"
        assert result["code"] == ErrorCode.VALIDATION_ERROR
        assert result["details"]["errors"] == errors


class TestNotFoundErrorResponse:
    """Tests for not_found_error_response factory."""

    def test_creates_lsoa_not_found_error(self):
        """Should use LSOA_NOT_FOUND for LSOA resources."""
        result = not_found_error_response("LSOA", "E01000001")
        assert result["error"] == "LSOA not found"
        assert result["code"] == ErrorCode.LSOA_NOT_FOUND
        assert result["details"]["lsoa_code"] == "E01000001"

    def test_creates_generic_not_found_error(self):
        """Should use RESOURCE_NOT_FOUND for other resources."""
        result = not_found_error_response("User", "123")
        assert result["error"] == "User not found"
        assert result["code"] == ErrorCode.RESOURCE_NOT_FOUND
        assert result["details"]["user_code"] == "123"


class TestInvalidCoordinatesErrorResponse:
    """Tests for invalid_coordinates_error_response factory."""

    def test_creates_invalid_coordinates_error(self):
        """Should create 400 error response."""
        result = invalid_coordinates_error_response(-0.5, 52.0)
        assert result["error"] == "Coordinates outside London"
        assert result["code"] == ErrorCode.INVALID_COORDINATES
        assert result["details"]["lng"] == -0.5
        assert result["details"]["lat"] == 52.0

    def test_accepts_custom_reason(self):
        """Should use custom reason if provided."""
        result = invalid_coordinates_error_response(-0.5, 52.0, "Out of bounds")
        assert result["error"] == "Out of bounds"


class TestServiceUnavailableErrorResponse:
    """Tests for service_unavailable_error_response factory."""

    def test_creates_service_unavailable_error(self):
        """Should create 503 error response."""
        result = service_unavailable_error_response("DuckDB", "Connection failed")
        assert result["error"] == "DuckDB service unavailable"
        assert result["code"] == ErrorCode.SERVICE_UNAVAILABLE
        assert result["details"]["service"] == "DuckDB"
        assert result["details"]["reason"] == "Connection failed"

    def test_handles_no_reason(self):
        """Should handle missing reason."""
        result = service_unavailable_error_response("DuckDB")
        assert result["details"] is None


class TestInternalErrorResponse:
    """Tests for internal_error_response factory."""

    def test_creates_internal_error(self):
        """Should create 500 error response."""
        result = internal_error_response()
        assert result["error"] == "Internal server error"
        assert result["code"] == ErrorCode.INTERNAL_ERROR
        assert result["details"] is None

    def test_never_exposes_details(self):
        """Should always have None details for security."""
        result = internal_error_response()
        assert result["details"] is None


# ============================================================================
# Exception Handler Tests (using test client)
# ============================================================================


@pytest.fixture
def test_app():
    """Create test FastAPI app with exception handlers."""
    app = FastAPI()
    register_exception_handlers(app)

    @app.get("/test-validation")
    async def test_validation(required_param: int):
        return {"value": required_param}

    @app.get("/test-lsoa-not-found")
    async def test_lsoa_not_found():
        raise LsoaNotFoundError("E01000001")

    @app.get("/test-invalid-coordinates")
    async def test_invalid_coords():
        raise InvalidCoordinatesError(-5.0, 60.0, "Coordinates outside London")

    @app.get("/test-service-unavailable")
    async def test_service_unavailable():
        raise ServiceUnavailableError("DuckDB", "Connection timeout")

    @app.get("/test-generic-exception")
    async def test_generic_exception():
        raise RuntimeError("Unexpected internal error")

    @app.get("/test-service-validation")
    async def test_service_validation():
        raise ServiceValidationError(
            field="lsoa_code",
            value="INVALID",
            reason="Must match pattern E/W followed by 8 digits",
        )

    return app


@pytest.fixture
def client(test_app):
    """Create test client."""
    return TestClient(test_app, raise_server_exceptions=False)


class TestValidationExceptionHandler:
    """Tests for validation exception handler."""

    def test_returns_422_for_validation_error(self, client):
        """Should return 422 status for validation errors."""
        response = client.get("/test-validation")
        assert response.status_code == 422

    def test_returns_structured_error(self, client):
        """Should return structured error response."""
        response = client.get("/test-validation")
        data = response.json()
        assert "error" in data
        assert "code" in data
        assert "details" in data
        assert data["code"] == ErrorCode.VALIDATION_ERROR

    def test_includes_field_errors(self, client):
        """Should include field-level error details."""
        response = client.get("/test-validation")
        data = response.json()
        assert "errors" in data["details"]
        errors = data["details"]["errors"]
        assert len(errors) > 0
        assert "field" in errors[0]
        assert "message" in errors[0]


class TestLsoaNotFoundExceptionHandler:
    """Tests for LSOA not found exception handler."""

    def test_returns_404_for_lsoa_not_found(self, client):
        """Should return 404 status."""
        response = client.get("/test-lsoa-not-found")
        assert response.status_code == 404

    def test_returns_lsoa_not_found_code(self, client):
        """Should return LSOA_NOT_FOUND code."""
        response = client.get("/test-lsoa-not-found")
        data = response.json()
        assert data["code"] == ErrorCode.LSOA_NOT_FOUND

    def test_includes_lsoa_code_in_details(self, client):
        """Should include LSOA code in details."""
        response = client.get("/test-lsoa-not-found")
        data = response.json()
        assert data["details"]["lsoa_code"] == "E01000001"


class TestInvalidCoordinatesExceptionHandler:
    """Tests for invalid coordinates exception handler."""

    def test_returns_400_for_invalid_coordinates(self, client):
        """Should return 400 status."""
        response = client.get("/test-invalid-coordinates")
        assert response.status_code == 400

    def test_returns_invalid_coordinates_code(self, client):
        """Should return INVALID_COORDINATES code."""
        response = client.get("/test-invalid-coordinates")
        data = response.json()
        assert data["code"] == ErrorCode.INVALID_COORDINATES

    def test_includes_coordinates_in_details(self, client):
        """Should include lng/lat in details."""
        response = client.get("/test-invalid-coordinates")
        data = response.json()
        assert data["details"]["lng"] == -5.0
        assert data["details"]["lat"] == 60.0

    def test_includes_reason_in_error(self, client):
        """Should include reason in error message."""
        response = client.get("/test-invalid-coordinates")
        data = response.json()
        assert data["error"] == "Coordinates outside London"


class TestServiceUnavailableExceptionHandler:
    """Tests for service unavailable exception handler."""

    def test_returns_503_for_service_unavailable(self, client):
        """Should return 503 status."""
        response = client.get("/test-service-unavailable")
        assert response.status_code == 503

    def test_returns_service_unavailable_code(self, client):
        """Should return SERVICE_UNAVAILABLE code."""
        response = client.get("/test-service-unavailable")
        data = response.json()
        assert data["code"] == ErrorCode.SERVICE_UNAVAILABLE

    def test_includes_service_name(self, client):
        """Should include service name in error message."""
        response = client.get("/test-service-unavailable")
        data = response.json()
        assert "DuckDB" in data["error"]


class TestServiceValidationExceptionHandler:
    """Tests for service-level validation exception handler."""

    def test_returns_400_for_service_validation_error(self, client):
        """Should return 400 status (not 422) for service-level validation."""
        response = client.get("/test-service-validation")
        assert response.status_code == 400

    def test_returns_validation_error_code(self, client):
        """Should return VALIDATION_ERROR code."""
        response = client.get("/test-service-validation")
        data = response.json()
        assert data["code"] == ErrorCode.VALIDATION_ERROR

    def test_includes_field_in_details(self, client):
        """Should include field name in details."""
        response = client.get("/test-service-validation")
        data = response.json()
        assert data["details"]["field"] == "lsoa_code"

    def test_includes_value_in_details(self, client):
        """Should include invalid value in details."""
        response = client.get("/test-service-validation")
        data = response.json()
        assert data["details"]["value"] == "INVALID"

    def test_includes_reason_in_details(self, client):
        """Should include reason in details."""
        response = client.get("/test-service-validation")
        data = response.json()
        assert "Must match pattern" in data["details"]["reason"]

    def test_error_message_includes_field_name(self, client):
        """Should include field name in error message."""
        response = client.get("/test-service-validation")
        data = response.json()
        assert "lsoa_code" in data["error"]


class TestGenericExceptionHandler:
    """Tests for generic exception handler."""

    def test_returns_500_for_unexpected_errors(self, client):
        """Should return 500 status for unhandled exceptions."""
        response = client.get("/test-generic-exception")
        assert response.status_code == 500

    def test_returns_internal_error_code(self, client):
        """Should return INTERNAL_ERROR code."""
        response = client.get("/test-generic-exception")
        data = response.json()
        assert data["code"] == ErrorCode.INTERNAL_ERROR

    def test_does_not_expose_internal_details(self, client):
        """Should NOT expose internal error details."""
        response = client.get("/test-generic-exception")
        data = response.json()
        # Verify no sensitive information is leaked
        assert data["details"] is None
        assert "Unexpected internal error" not in data["error"]
        assert data["error"] == "Internal server error"


class TestRegisterExceptionHandlers:
    """Tests for register_exception_handlers function."""

    def test_registers_all_handlers(self):
        """Should register all exception handlers."""
        app = FastAPI()
        register_exception_handlers(app)

        # Check that handlers are registered
        assert RequestValidationError in app.exception_handlers
        assert ServiceValidationError in app.exception_handlers
        assert LsoaNotFoundError in app.exception_handlers
        assert InvalidCoordinatesError in app.exception_handlers
        assert ServiceUnavailableError in app.exception_handlers
        assert Exception in app.exception_handlers


# ============================================================================
# Integration Tests with Actual Endpoints
# ============================================================================


class TestErrorFormatConsistency:
    """Tests verifying all errors follow the same format."""

    def test_all_errors_have_required_fields(self, client):
        """All error responses should have error, code, details fields."""
        endpoints = [
            "/test-validation",
            "/test-service-validation",
            "/test-lsoa-not-found",
            "/test-invalid-coordinates",
            "/test-service-unavailable",
            "/test-generic-exception",
        ]

        for endpoint in endpoints:
            response = client.get(endpoint)
            data = response.json()
            assert "error" in data, f"Missing 'error' in {endpoint}"
            assert "code" in data, f"Missing 'code' in {endpoint}"
            assert "details" in data, f"Missing 'details' in {endpoint}"

    def test_all_codes_are_screaming_snake_case(self, client):
        """All error codes should be SCREAMING_SNAKE_CASE."""
        endpoints = [
            "/test-validation",
            "/test-service-validation",
            "/test-lsoa-not-found",
            "/test-invalid-coordinates",
            "/test-service-unavailable",
            "/test-generic-exception",
        ]

        for endpoint in endpoints:
            response = client.get(endpoint)
            data = response.json()
            code = data["code"]
            assert code == code.upper(), f"Code not uppercase: {code}"
            assert "_" in code or code.isalpha(), f"Code not snake_case: {code}"

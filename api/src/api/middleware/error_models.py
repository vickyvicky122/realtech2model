"""Centralized error response models and error codes."""

from typing import Any

from pydantic import BaseModel


class ErrorCode:
    """Machine-readable error codes for API responses."""

    VALIDATION_ERROR = "VALIDATION_ERROR"
    INVALID_COORDINATES = "INVALID_COORDINATES"
    LSOA_NOT_FOUND = "LSOA_NOT_FOUND"
    RESOURCE_NOT_FOUND = "RESOURCE_NOT_FOUND"
    SERVICE_UNAVAILABLE = "SERVICE_UNAVAILABLE"
    INTERNAL_ERROR = "INTERNAL_ERROR"


class ErrorResponse(BaseModel):
    """Structured error response model for all API errors.

    Attributes:
        error: Human-readable error message.
        code: Machine-readable error code (SCREAMING_SNAKE_CASE).
        details: Optional additional error details (field errors, context, etc.).
    """

    error: str
    code: str
    details: dict[str, Any] | None = None


def create_error_response(
    error: str,
    code: str,
    details: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Create a standardized error response dictionary.

    Args:
        error: Human-readable error message.
        code: Machine-readable error code.
        details: Optional additional error details.

    Returns:
        Dictionary matching ErrorResponse schema.
    """
    return ErrorResponse(error=error, code=code, details=details).model_dump()


def validation_error_response(errors: list[dict[str, Any]]) -> dict[str, Any]:
    """Create error response for validation errors.

    Args:
        errors: List of validation error details from Pydantic.

    Returns:
        Structured error response for 422 status.
    """
    return create_error_response(
        error="Validation error",
        code=ErrorCode.VALIDATION_ERROR,
        details={"errors": errors},
    )


def not_found_error_response(
    resource_type: str,
    resource_id: str,
) -> dict[str, Any]:
    """Create error response for not found errors.

    Args:
        resource_type: Type of resource (e.g., "LSOA").
        resource_id: ID of the resource that wasn't found.

    Returns:
        Structured error response for 404 status.
    """
    code = (
        ErrorCode.LSOA_NOT_FOUND
        if resource_type.upper() == "LSOA"
        else ErrorCode.RESOURCE_NOT_FOUND
    )
    return create_error_response(
        error=f"{resource_type} not found",
        code=code,
        details={f"{resource_type.lower()}_code": resource_id},
    )


def invalid_coordinates_error_response(
    lng: float,
    lat: float,
    reason: str = "Coordinates outside London",
) -> dict[str, Any]:
    """Create error response for invalid coordinates.

    Args:
        lng: Longitude value.
        lat: Latitude value.
        reason: Explanation of why coordinates are invalid.

    Returns:
        Structured error response for 400 status.
    """
    return create_error_response(
        error=reason,
        code=ErrorCode.INVALID_COORDINATES,
        details={"lng": lng, "lat": lat},
    )


def service_unavailable_error_response(
    service_name: str,
    reason: str | None = None,
) -> dict[str, Any]:
    """Create error response for service unavailable errors.

    Args:
        service_name: Name of the unavailable service.
        reason: Optional reason for unavailability.

    Returns:
        Structured error response for 503 status.
    """
    return create_error_response(
        error=f"{service_name} service unavailable",
        code=ErrorCode.SERVICE_UNAVAILABLE,
        details={"service": service_name, "reason": reason} if reason else None,
    )


def internal_error_response() -> dict[str, Any]:
    """Create error response for internal server errors.

    SECURITY: Never includes internal details to prevent information leakage.

    Returns:
        Structured error response for 500 status.
    """
    return create_error_response(
        error="Internal server error",
        code=ErrorCode.INTERNAL_ERROR,
        details=None,
    )

"""Global exception handlers for consistent API error responses."""

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from loguru import logger

from src.api.middleware.error_models import (
    ErrorCode,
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
from src.services.validation import ValidationError


async def validation_exception_handler(
    request: Request,
    exc: RequestValidationError,
) -> JSONResponse:
    """Handle Pydantic/FastAPI validation errors.

    Returns HTTP 422 with field-specific error details.
    """
    errors = exc.errors()

    # Simplify error details for response
    simplified_errors = [
        {
            "field": ".".join(str(loc) for loc in err.get("loc", [])),
            "message": err.get("msg", "Validation error"),
            "type": err.get("type", "unknown"),
        }
        for err in errors
    ]

    logger.warning(
        "Validation error",
        path=request.url.path,
        method=request.method,
        errors=simplified_errors,
    )

    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content=validation_error_response(simplified_errors),
    )


async def lsoa_not_found_exception_handler(
    request: Request,
    exc: LsoaNotFoundError,
) -> JSONResponse:
    """Handle LSOA not found errors.

    Returns HTTP 404 with LSOA_NOT_FOUND code.
    """
    logger.warning(
        "LSOA not found",
        path=request.url.path,
        method=request.method,
        lsoa_code=exc.lsoa_code,
    )

    return JSONResponse(
        status_code=status.HTTP_404_NOT_FOUND,
        content=not_found_error_response("LSOA", exc.lsoa_code),
    )


async def service_validation_exception_handler(
    request: Request,
    exc: ValidationError,
) -> JSONResponse:
    """Handle service-level validation errors (e.g., invalid LSOA code format).

    Returns HTTP 400 with VALIDATION_ERROR code.
    """
    logger.warning(
        "Service validation error",
        path=request.url.path,
        method=request.method,
        field=exc.field,
        value=exc.value,
        reason=exc.reason,
    )

    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content=create_error_response(
            error=f"Invalid {exc.field}",
            code=ErrorCode.VALIDATION_ERROR,
            details={"field": exc.field, "value": exc.value, "reason": exc.reason},
        ),
    )


async def invalid_coordinates_exception_handler(
    request: Request,
    exc: InvalidCoordinatesError,
) -> JSONResponse:
    """Handle invalid coordinates errors.

    Returns HTTP 400 with INVALID_COORDINATES code.
    """
    logger.warning(
        "Invalid coordinates",
        path=request.url.path,
        method=request.method,
        lng=exc.lng,
        lat=exc.lat,
        reason=exc.reason,
    )

    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content=invalid_coordinates_error_response(exc.lng, exc.lat, exc.reason),
    )


async def service_unavailable_exception_handler(
    request: Request,
    exc: ServiceUnavailableError,
) -> JSONResponse:
    """Handle service unavailable errors.

    Returns HTTP 503 with SERVICE_UNAVAILABLE code.
    """
    logger.error(
        "Service unavailable",
        path=request.url.path,
        method=request.method,
        service=exc.service_name,
        reason=exc.reason,
    )

    return JSONResponse(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        content=service_unavailable_error_response(exc.service_name, exc.reason),
    )


async def generic_exception_handler(
    request: Request,
    exc: Exception,
) -> JSONResponse:
    """Handle all unhandled exceptions.

    SECURITY: Never exposes internal error details.
    Returns HTTP 500 with INTERNAL_ERROR code.
    """
    # Log full error details for debugging (not sent to client)
    logger.error(
        "Unhandled exception",
        path=request.url.path,
        method=request.method,
        error_type=type(exc).__name__,
        error=str(exc),
        exc_info=True,
    )

    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content=internal_error_response(),
    )


def register_exception_handlers(app: FastAPI) -> None:
    """Register all exception handlers with the FastAPI app.

    Args:
        app: FastAPI application instance.
    """
    app.add_exception_handler(
        RequestValidationError,
        validation_exception_handler,
    )
    app.add_exception_handler(
        ValidationError,
        service_validation_exception_handler,
    )
    app.add_exception_handler(
        LsoaNotFoundError,
        lsoa_not_found_exception_handler,
    )
    app.add_exception_handler(
        InvalidCoordinatesError,
        invalid_coordinates_exception_handler,
    )
    app.add_exception_handler(
        ServiceUnavailableError,
        service_unavailable_exception_handler,
    )
    app.add_exception_handler(
        Exception,
        generic_exception_handler,
    )

    logger.debug("Exception handlers registered")

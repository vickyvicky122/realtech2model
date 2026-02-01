"""LSOA summary endpoint router."""

import time

from fastapi import APIRouter, Request
from loguru import logger

from src.api.dependencies import get_duckdb
from src.api.middleware.error_models import ErrorResponse
from src.models.market import LsoaSummaryResponse
from src.services.lsoa_service import LsoaService


router = APIRouter(tags=["lsoa"])


@router.get(
    "/lsoa/{lsoa_code}",
    response_model=LsoaSummaryResponse,
    responses={
        400: {"model": ErrorResponse, "description": "Invalid LSOA code format"},
        404: {"model": ErrorResponse, "description": "LSOA not found"},
        503: {"model": ErrorResponse, "description": "Service unavailable"},
    },
    summary="Get LSOA summary",
    description="Retrieve comprehensive market intelligence for an LSOA including predictions, compartment classification, metrics, and investment signal.",
)
async def get_lsoa_summary(
    request: Request,
    lsoa_code: str,
) -> LsoaSummaryResponse:
    """Get comprehensive summary for an LSOA.

    Returns all available data for the specified LSOA:
    - Predicted price with confidence interval
    - SIR compartment classification (S/I/R)
    - Transition probability
    - Rental yield estimate
    - Anomaly score (price deviation)
    - Investment signal with explanation

    Exceptions are handled by global exception handlers:
    - ValidationError -> 400
    - LsoaNotFoundError -> 404
    - ServiceUnavailableError -> 503
    - Other exceptions -> 500
    """
    start_time = time.time()

    logger.info("LSOA summary request received", lsoa_code=lsoa_code)

    # Get DuckDB client
    duckdb_client = get_duckdb(request)

    # Create service
    lsoa_service = LsoaService(duckdb_client)

    # Get LSOA summary - exceptions propagate to global handlers
    summary = lsoa_service.get_summary(lsoa_code)

    elapsed_ms = (time.time() - start_time) * 1000
    logger.info(
        "LSOA summary retrieved successfully",
        lsoa_code=lsoa_code,
        predicted_price=summary.predicted_price,
        signal=summary.signal,
        elapsed_ms=round(elapsed_ms, 2),
    )

    return summary

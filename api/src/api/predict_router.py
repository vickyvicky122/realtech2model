"""Predict endpoint router for property valuations."""

import time

from fastapi import APIRouter, Request
from loguru import logger

from src.api.dependencies import get_duckdb, get_predictor
from src.api.middleware.error_models import ErrorResponse
from src.models.prediction import (
    PredictionRequest,
    PredictionResponse,
)
from src.services.exceptions import InvalidCoordinatesError, ServiceUnavailableError
from src.spatial.queries import get_lsoa_by_coordinates


router = APIRouter(tags=["predictions"])


def lookup_lsoa_code(
    duckdb_client,
    lng: float,
    lat: float,
) -> str | None:
    """Look up LSOA code for given coordinates.

    Args:
        duckdb_client: DuckDB client instance, or None if unavailable.
        lng: Longitude coordinate.
        lat: Latitude coordinate.

    Returns:
        LSOA code if found, None otherwise.
    """
    if duckdb_client is None:
        logger.debug("LSOA lookup skipped - DuckDB client unavailable")
        return None

    try:
        result = get_lsoa_by_coordinates(duckdb_client, lng, lat)
        if len(result) > 0 and "lsoa_code" in result.columns:
            lsoa_code = str(result["lsoa_code"].iloc[0])
            logger.debug("LSOA lookup successful", lng=lng, lat=lat, lsoa_code=lsoa_code)
            return lsoa_code
        logger.debug("LSOA lookup returned no results", lng=lng, lat=lat)
        return None
    except Exception as e:
        logger.warning(
            "LSOA lookup failed - continuing without LSOA code",
            lng=lng,
            lat=lat,
            error=str(e),
        )
        return None


@router.post(
    "/predict",
    response_model=PredictionResponse,
    responses={
        400: {"model": ErrorResponse, "description": "Invalid coordinates"},
        422: {"model": ErrorResponse, "description": "Validation error"},
        503: {"model": ErrorResponse, "description": "Service unavailable"},
    },
    summary="Get property valuation prediction",
    description="Generate a property price prediction with confidence interval for a London location.",
)
async def predict(
    request: Request,
    body: PredictionRequest,
) -> PredictionResponse:
    """Generate a property valuation prediction.

    Accepts coordinates and property features, returns a predicted price
    with confidence interval and confidence score.

    The prediction uses a RCK + XGBoost ensemble model with kriging variance
    for uncertainty quantification.
    """
    start_time = time.time()

    # Get dependencies
    predictor = get_predictor(request)
    duckdb_client = get_duckdb(request)

    logger.info(
        "Prediction request received",
        lng=body.lng,
        lat=body.lat,
        property_type=body.features.property_type,
        bedrooms=body.features.bedrooms,
    )

    # Check if predictor is available
    if predictor is None:
        raise ServiceUnavailableError("Prediction", "Model not loaded")

    # Look up LSOA code for coordinates
    lsoa_code = lookup_lsoa_code(duckdb_client, body.lng, body.lat)

    # Prepare features dict for predictor
    features = {
        "property_type": body.features.property_type,
        "bedrooms": body.features.bedrooms,
        "bathrooms": body.features.bathrooms,
    }
    if body.features.floor_area_sqm is not None:
        features["floor_area_sqm"] = body.features.floor_area_sqm

    try:
        # Generate prediction
        result = predictor.predict(
            lng=body.lng,
            lat=body.lat,
            features=features,
            lsoa_code=lsoa_code,
        )

        elapsed_ms = (time.time() - start_time) * 1000
        logger.info(
            "Prediction generated successfully",
            lng=body.lng,
            lat=body.lat,
            predicted_price=result.predicted_price,
            confidence=result.confidence,
            lsoa_code=result.lsoa_code,
            elapsed_ms=round(elapsed_ms, 2),
        )

        return PredictionResponse(
            predicted_price=result.predicted_price,
            confidence_interval=result.confidence_interval,
            confidence=result.confidence,
            lsoa_code=result.lsoa_code,
        )

    except ValueError as e:
        # Coordinates outside London bounds
        raise InvalidCoordinatesError(body.lng, body.lat, str(e))

    except RuntimeError as e:
        # Model not loaded (shouldn't happen if predictor is not None, but handle it)
        raise ServiceUnavailableError("Prediction", str(e))

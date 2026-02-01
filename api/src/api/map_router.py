"""Map tiles endpoint router.

Provides LSOA market heat data for map visualization.
"""

import time

from fastapi import APIRouter, Request
from loguru import logger

from src.api.dependencies import get_duckdb
from src.api.middleware.error_models import ErrorResponse
from src.core.redis import get_redis
from src.models.map_schemas import MapTileResponse
from src.services.map_tile_service import MapTileService


router = APIRouter(prefix="/map", tags=["map"])


@router.get(
    "/tiles",
    response_model=MapTileResponse,
    responses={
        503: {"model": ErrorResponse, "description": "Service unavailable"},
    },
    summary="Get all LSOA market heat data",
    description="Returns GeoJSON FeatureCollection with market heat data for all LSOAs. "
    "Used by the frontend to color LSOA polygons on the map.",
)
async def get_map_tiles(request: Request) -> MapTileResponse:
    """Get all LSOA market heat data for map visualization.

    Returns lightweight LSOA data for map coloring:
    - **lsoa_code**: LSOA identifier for client-side join with Mapbox tileset
    - **market_heat**: -100 to +100 (negative = opportunity, positive = hot)
    - **predicted_price**: Predicted property price for the LSOA
    - **signal**: Investment recommendation (STRONG_BUY, BUY, HOLD, AVOID, SELL, FILTERED)

    Response is cached with quarterly TTL (90 days).
    Geometry is NOT included as LSOA boundaries are served via Mapbox vector tiles.

    Exceptions are handled by global exception handlers:
    - ServiceUnavailableError -> 503
    - Other exceptions -> 500

    Returns:
        GeoJSON FeatureCollection with all LSOA features.
    """
    start_time = time.time()

    logger.info("Map tiles request received")

    # Get dependencies
    duckdb_client = get_duckdb(request)

    # Get Redis client (may be None if unavailable)
    try:
        redis_client = await get_redis()
    except Exception as e:
        logger.warning("Redis unavailable for map tiles", error=str(e))
        redis_client = None

    # Create service
    service = MapTileService(duckdb_client, redis_client)

    # Get tiles - exceptions propagate to global handlers
    response = await service.get_all_tiles()

    elapsed_ms = (time.time() - start_time) * 1000
    logger.info(
        "Map tiles retrieved successfully",
        feature_count=len(response.features),
        elapsed_ms=round(elapsed_ms, 2),
    )

    return response

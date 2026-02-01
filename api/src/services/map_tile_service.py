"""Map tile service for LSOA market heat data.

Provides aggregated LSOA data for map visualization with Redis caching.
"""

from typing import TYPE_CHECKING

from loguru import logger
from redis.asyncio import Redis

from src.models.map_schemas import (
    MapTileFeature,
    MapTileProperties,
    MapTileResponse,
)
from src.services.exceptions import ServiceUnavailableError
from src.spatial.queries import get_map_tile_data

if TYPE_CHECKING:
    from src.spatial.duckdb_client import DuckDBClient


# Cache configuration
CACHE_KEY = "map:tiles:all"
CACHE_TTL_SECONDS = 90 * 24 * 60 * 60  # 90 days (quarterly data refresh)

# Valid signal values for data validation
VALID_SIGNALS = ("STRONG_BUY", "BUY", "HOLD", "AVOID", "SELL", "FILTERED")
DEFAULT_SIGNAL = "FILTERED"


class MapTileService:
    """Service for retrieving LSOA market heat data for map visualization.

    Provides GeoJSON FeatureCollection with all LSOA summaries.
    Uses Redis caching with quarterly TTL for performance.
    """

    def __init__(
        self,
        duckdb_client: "DuckDBClient | None",
        redis_client: Redis | None = None,
    ) -> None:
        """Initialize the map tile service.

        Args:
            duckdb_client: DuckDB client for querying GeoParquet data.
            redis_client: Optional Redis client for caching.
        """
        self._duckdb = duckdb_client
        self._redis = redis_client

    def _ensure_available(self) -> None:
        """Check that service dependencies are available.

        Raises:
            ServiceUnavailableError: If DuckDB client is not available.
        """
        if self._duckdb is None:
            logger.error("MapTileService unavailable - DuckDB client is None")
            raise ServiceUnavailableError(
                "MapTileService",
                reason="DuckDB client not initialized",
            )

    async def get_all_tiles(self) -> MapTileResponse:
        """Get all LSOA market heat data for map visualization.

        Returns GeoJSON FeatureCollection with lightweight LSOA data.
        Uses cache-first strategy with Redis.

        Returns:
            MapTileResponse containing all LSOA features.

        Raises:
            ServiceUnavailableError: If DuckDB client is unavailable.
        """
        self._ensure_available()

        # Try cache first
        if self._redis is not None:
            try:
                cached = await self._redis.get(CACHE_KEY)
                if cached:
                    logger.debug("Map tiles cache hit")
                    return MapTileResponse.model_validate_json(cached)
                logger.debug("Map tiles cache miss")
            except Exception as e:
                logger.warning("Redis cache read failed", error=str(e))

        # Query DuckDB for all LSOA data
        logger.info("Fetching map tile data from DuckDB")
        df = get_map_tile_data(self._duckdb)

        # Transform to GeoJSON features
        features: list[MapTileFeature] = []
        for row in df.itertuples():
            # Validate signal value
            signal = str(row.signal)
            if signal not in VALID_SIGNALS:
                logger.warning(
                    "Invalid signal in map tile data, using default",
                    lsoa_code=row.lsoa_code,
                    signal=signal,
                )
                signal = DEFAULT_SIGNAL

            # Clamp market_heat to valid range
            market_heat = float(row.market_heat)
            market_heat = max(-100.0, min(100.0, market_heat))

            feature = MapTileFeature(
                properties=MapTileProperties(
                    lsoa_code=str(row.lsoa_code),
                    market_heat=market_heat,
                    predicted_price=float(row.predicted_price),
                    signal=signal,
                )
            )
            features.append(feature)

        response = MapTileResponse(features=features)

        logger.info(
            "Map tile data fetched successfully",
            feature_count=len(features),
        )

        # Cache the result
        if self._redis is not None:
            try:
                await self._redis.set(
                    CACHE_KEY,
                    response.model_dump_json(),
                    ex=CACHE_TTL_SECONDS,
                )
                logger.debug(
                    "Map tiles cached",
                    ttl_days=CACHE_TTL_SECONDS // (24 * 60 * 60),
                )
            except Exception as e:
                logger.warning("Redis cache write failed", error=str(e))

        return response

    async def invalidate_cache(self) -> bool:
        """Invalidate the map tiles cache.

        Call this when prediction data is refreshed.

        Returns:
            True if cache was invalidated, False if Redis unavailable.
        """
        if self._redis is None:
            logger.warning("Cannot invalidate cache - Redis not available")
            return False

        try:
            await self._redis.delete(CACHE_KEY)
            logger.info("Map tiles cache invalidated")
            return True
        except Exception as e:
            logger.error("Failed to invalidate map tiles cache", error=str(e))
            return False

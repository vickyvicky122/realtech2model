"""Tests for the map tile service."""

import json
from unittest.mock import AsyncMock, MagicMock, patch

import pandas as pd
import pytest

from src.models.map_schemas import MapTileResponse
from src.services.exceptions import ServiceUnavailableError
from src.services.map_tile_service import (
    CACHE_KEY,
    CACHE_TTL_SECONDS,
    MapTileService,
)


@pytest.fixture
def mock_duckdb_client() -> MagicMock:
    """Create a mock DuckDB client."""
    return MagicMock()


@pytest.fixture
def mock_redis_client() -> AsyncMock:
    """Create a mock Redis client."""
    return AsyncMock()


@pytest.fixture
def sample_df() -> pd.DataFrame:
    """Create sample DataFrame for testing."""
    return pd.DataFrame(
        {
            "lsoa_code": ["E01000001", "E01000002", "E01000003"],
            "market_heat": [25.5, -15.2, 0.0],
            "predicted_price": [450000.0, 380000.0, 420000.0],
            "signal": ["HOLD", "BUY", "STRONG_BUY"],
        }
    )


class TestMapTileServiceInit:
    """Tests for MapTileService initialization."""

    def test_init_with_duckdb_and_redis(
        self, mock_duckdb_client: MagicMock, mock_redis_client: AsyncMock
    ) -> None:
        """Service initializes with both clients."""
        service = MapTileService(mock_duckdb_client, mock_redis_client)
        assert service._duckdb is mock_duckdb_client
        assert service._redis is mock_redis_client

    def test_init_with_duckdb_only(self, mock_duckdb_client: MagicMock) -> None:
        """Service initializes without Redis."""
        service = MapTileService(mock_duckdb_client)
        assert service._duckdb is mock_duckdb_client
        assert service._redis is None

    def test_init_with_none_duckdb(self) -> None:
        """Service initializes with None DuckDB client."""
        service = MapTileService(None)
        assert service._duckdb is None


class TestMapTileServiceAvailability:
    """Tests for service availability checks."""

    def test_ensure_available_with_client(
        self, mock_duckdb_client: MagicMock
    ) -> None:
        """No error when DuckDB client is available."""
        service = MapTileService(mock_duckdb_client)
        service._ensure_available()  # Should not raise

    def test_ensure_available_without_client(self) -> None:
        """Raises ServiceUnavailableError when DuckDB client is None."""
        service = MapTileService(None)
        with pytest.raises(ServiceUnavailableError) as exc_info:
            service._ensure_available()
        assert exc_info.value.service_name == "MapTileService"
        assert "DuckDB client not initialized" in exc_info.value.reason


class TestGetAllTiles:
    """Tests for get_all_tiles method."""

    @pytest.mark.asyncio
    async def test_get_all_tiles_cache_hit(
        self,
        mock_duckdb_client: MagicMock,
        mock_redis_client: AsyncMock,
    ) -> None:
        """Returns cached data on cache hit."""
        cached_response = {
            "type": "FeatureCollection",
            "features": [
                {
                    "type": "Feature",
                    "properties": {
                        "lsoa_code": "E01000001",
                        "market_heat": 25.5,
                        "predicted_price": 450000.0,
                        "signal": "HOLD",
                    },
                    "geometry": None,
                }
            ],
        }
        mock_redis_client.get.return_value = json.dumps(cached_response)

        service = MapTileService(mock_duckdb_client, mock_redis_client)
        result = await service.get_all_tiles()

        assert isinstance(result, MapTileResponse)
        assert len(result.features) == 1
        assert result.features[0].properties.lsoa_code == "E01000001"
        mock_redis_client.get.assert_called_once_with(CACHE_KEY)

    @pytest.mark.asyncio
    async def test_get_all_tiles_cache_miss(
        self,
        mock_duckdb_client: MagicMock,
        mock_redis_client: AsyncMock,
        sample_df: pd.DataFrame,
    ) -> None:
        """Queries DuckDB on cache miss and caches result."""
        mock_redis_client.get.return_value = None

        with patch(
            "src.services.map_tile_service.get_map_tile_data",
            return_value=sample_df,
        ):
            service = MapTileService(mock_duckdb_client, mock_redis_client)
            result = await service.get_all_tiles()

        assert isinstance(result, MapTileResponse)
        assert len(result.features) == 3
        assert result.features[0].properties.lsoa_code == "E01000001"
        assert result.features[0].properties.market_heat == 25.5
        assert result.features[1].properties.signal == "BUY"

        # Verify cache was set
        mock_redis_client.set.assert_called_once()
        call_args = mock_redis_client.set.call_args
        assert call_args[0][0] == CACHE_KEY
        assert call_args[1]["ex"] == CACHE_TTL_SECONDS

    @pytest.mark.asyncio
    async def test_get_all_tiles_without_redis(
        self,
        mock_duckdb_client: MagicMock,
        sample_df: pd.DataFrame,
    ) -> None:
        """Works without Redis (no caching)."""
        with patch(
            "src.services.map_tile_service.get_map_tile_data",
            return_value=sample_df,
        ):
            service = MapTileService(mock_duckdb_client, None)
            result = await service.get_all_tiles()

        assert isinstance(result, MapTileResponse)
        assert len(result.features) == 3

    @pytest.mark.asyncio
    async def test_get_all_tiles_invalid_signal(
        self,
        mock_duckdb_client: MagicMock,
    ) -> None:
        """Invalid signal is replaced with FILTERED."""
        df = pd.DataFrame(
            {
                "lsoa_code": ["E01000001"],
                "market_heat": [25.5],
                "predicted_price": [450000.0],
                "signal": ["INVALID_SIGNAL"],
            }
        )

        with patch(
            "src.services.map_tile_service.get_map_tile_data",
            return_value=df,
        ):
            service = MapTileService(mock_duckdb_client, None)
            result = await service.get_all_tiles()

        assert result.features[0].properties.signal == "FILTERED"

    @pytest.mark.asyncio
    async def test_get_all_tiles_market_heat_clamping(
        self,
        mock_duckdb_client: MagicMock,
    ) -> None:
        """Market heat values are clamped to -100 to +100 range."""
        df = pd.DataFrame(
            {
                "lsoa_code": ["E01000001", "E01000002"],
                "market_heat": [150.0, -200.0],  # Out of range
                "predicted_price": [450000.0, 380000.0],
                "signal": ["HOLD", "BUY"],
            }
        )

        with patch(
            "src.services.map_tile_service.get_map_tile_data",
            return_value=df,
        ):
            service = MapTileService(mock_duckdb_client, None)
            result = await service.get_all_tiles()

        assert result.features[0].properties.market_heat == 100.0
        assert result.features[1].properties.market_heat == -100.0

    @pytest.mark.asyncio
    async def test_get_all_tiles_service_unavailable(self) -> None:
        """Raises ServiceUnavailableError when DuckDB is None."""
        service = MapTileService(None)

        with pytest.raises(ServiceUnavailableError):
            await service.get_all_tiles()

    @pytest.mark.asyncio
    async def test_get_all_tiles_redis_read_error(
        self,
        mock_duckdb_client: MagicMock,
        mock_redis_client: AsyncMock,
        sample_df: pd.DataFrame,
    ) -> None:
        """Falls back to DuckDB when Redis read fails."""
        mock_redis_client.get.side_effect = Exception("Redis connection error")

        with patch(
            "src.services.map_tile_service.get_map_tile_data",
            return_value=sample_df,
        ):
            service = MapTileService(mock_duckdb_client, mock_redis_client)
            result = await service.get_all_tiles()

        assert isinstance(result, MapTileResponse)
        assert len(result.features) == 3

    @pytest.mark.asyncio
    async def test_get_all_tiles_redis_write_error(
        self,
        mock_duckdb_client: MagicMock,
        mock_redis_client: AsyncMock,
        sample_df: pd.DataFrame,
    ) -> None:
        """Continues successfully when Redis write fails."""
        mock_redis_client.get.return_value = None
        mock_redis_client.set.side_effect = Exception("Redis write error")

        with patch(
            "src.services.map_tile_service.get_map_tile_data",
            return_value=sample_df,
        ):
            service = MapTileService(mock_duckdb_client, mock_redis_client)
            result = await service.get_all_tiles()

        assert isinstance(result, MapTileResponse)
        assert len(result.features) == 3


class TestInvalidateCache:
    """Tests for cache invalidation."""

    @pytest.mark.asyncio
    async def test_invalidate_cache_success(
        self,
        mock_duckdb_client: MagicMock,
        mock_redis_client: AsyncMock,
    ) -> None:
        """Successfully invalidates cache."""
        mock_redis_client.delete.return_value = 1

        service = MapTileService(mock_duckdb_client, mock_redis_client)
        result = await service.invalidate_cache()

        assert result is True
        mock_redis_client.delete.assert_called_once_with(CACHE_KEY)

    @pytest.mark.asyncio
    async def test_invalidate_cache_no_redis(
        self,
        mock_duckdb_client: MagicMock,
    ) -> None:
        """Returns False when Redis not available."""
        service = MapTileService(mock_duckdb_client, None)
        result = await service.invalidate_cache()

        assert result is False

    @pytest.mark.asyncio
    async def test_invalidate_cache_error(
        self,
        mock_duckdb_client: MagicMock,
        mock_redis_client: AsyncMock,
    ) -> None:
        """Returns False when Redis delete fails."""
        mock_redis_client.delete.side_effect = Exception("Redis error")

        service = MapTileService(mock_duckdb_client, mock_redis_client)
        result = await service.invalidate_cache()

        assert result is False


class TestGeoJSONCompliance:
    """Tests for GeoJSON specification compliance (NFR14)."""

    @pytest.mark.asyncio
    async def test_response_is_feature_collection(
        self,
        mock_duckdb_client: MagicMock,
        sample_df: pd.DataFrame,
    ) -> None:
        """Response type is FeatureCollection."""
        with patch(
            "src.services.map_tile_service.get_map_tile_data",
            return_value=sample_df,
        ):
            service = MapTileService(mock_duckdb_client, None)
            result = await service.get_all_tiles()

        assert result.type == "FeatureCollection"

    @pytest.mark.asyncio
    async def test_features_are_feature_type(
        self,
        mock_duckdb_client: MagicMock,
        sample_df: pd.DataFrame,
    ) -> None:
        """Each feature has type Feature."""
        with patch(
            "src.services.map_tile_service.get_map_tile_data",
            return_value=sample_df,
        ):
            service = MapTileService(mock_duckdb_client, None)
            result = await service.get_all_tiles()

        for feature in result.features:
            assert feature.type == "Feature"

    @pytest.mark.asyncio
    async def test_features_have_properties(
        self,
        mock_duckdb_client: MagicMock,
        sample_df: pd.DataFrame,
    ) -> None:
        """Each feature has properties object."""
        with patch(
            "src.services.map_tile_service.get_map_tile_data",
            return_value=sample_df,
        ):
            service = MapTileService(mock_duckdb_client, None)
            result = await service.get_all_tiles()

        for feature in result.features:
            assert feature.properties is not None
            assert feature.properties.lsoa_code
            assert isinstance(feature.properties.market_heat, float)
            assert isinstance(feature.properties.predicted_price, float)
            assert feature.properties.signal

    @pytest.mark.asyncio
    async def test_geometry_is_null(
        self,
        mock_duckdb_client: MagicMock,
        sample_df: pd.DataFrame,
    ) -> None:
        """Geometry is null (served via Mapbox vector tiles)."""
        with patch(
            "src.services.map_tile_service.get_map_tile_data",
            return_value=sample_df,
        ):
            service = MapTileService(mock_duckdb_client, None)
            result = await service.get_all_tiles()

        for feature in result.features:
            assert feature.geometry is None

    @pytest.mark.asyncio
    async def test_json_serialization(
        self,
        mock_duckdb_client: MagicMock,
        sample_df: pd.DataFrame,
    ) -> None:
        """Response serializes to valid JSON."""
        with patch(
            "src.services.map_tile_service.get_map_tile_data",
            return_value=sample_df,
        ):
            service = MapTileService(mock_duckdb_client, None)
            result = await service.get_all_tiles()

        json_str = result.model_dump_json()
        parsed = json.loads(json_str)

        assert parsed["type"] == "FeatureCollection"
        assert "features" in parsed
        assert len(parsed["features"]) == 3

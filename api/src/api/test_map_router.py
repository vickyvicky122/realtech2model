"""Tests for the map tiles router."""

import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import status
from fastapi.testclient import TestClient

from src.main import app
from src.models.map_schemas import MapTileResponse
from src.services.exceptions import ServiceUnavailableError


@pytest.fixture
def client() -> TestClient:
    """Create test client."""
    return TestClient(app)


@pytest.fixture
def mock_map_tile_response() -> MapTileResponse:
    """Create mock map tile response."""
    return MapTileResponse(
        features=[
            {
                "type": "Feature",
                "properties": {
                    "lsoa_code": "E01000001",
                    "market_heat": 25.5,
                    "predicted_price": 450000.0,
                    "signal": "HOLD",
                },
                "geometry": None,
            },
            {
                "type": "Feature",
                "properties": {
                    "lsoa_code": "E01000002",
                    "market_heat": -15.2,
                    "predicted_price": 380000.0,
                    "signal": "BUY",
                },
                "geometry": None,
            },
        ]
    )


class TestGetMapTilesEndpoint:
    """Tests for GET /api/map/tiles endpoint."""

    def test_get_map_tiles_success(
        self,
        client: TestClient,
        mock_map_tile_response: MapTileResponse,
    ) -> None:
        """Returns 200 with GeoJSON FeatureCollection."""
        with patch(
            "src.api.map_router.get_duckdb"
        ) as mock_duckdb, patch(
            "src.api.map_router.get_redis"
        ) as mock_redis, patch(
            "src.api.map_router.MapTileService"
        ) as mock_service_class:
            mock_duckdb.return_value = MagicMock()
            mock_redis.return_value = AsyncMock()

            mock_service = AsyncMock()
            mock_service.get_all_tiles.return_value = mock_map_tile_response
            mock_service_class.return_value = mock_service

            response = client.get("/api/map/tiles")

        assert response.status_code == status.HTTP_200_OK

        data = response.json()
        assert data["type"] == "FeatureCollection"
        assert len(data["features"]) == 2
        assert data["features"][0]["type"] == "Feature"
        assert data["features"][0]["properties"]["lsoa_code"] == "E01000001"
        assert data["features"][0]["properties"]["market_heat"] == 25.5
        assert data["features"][0]["geometry"] is None

    def test_get_map_tiles_content_type(
        self,
        client: TestClient,
        mock_map_tile_response: MapTileResponse,
    ) -> None:
        """Response has correct content type."""
        with patch(
            "src.api.map_router.get_duckdb"
        ) as mock_duckdb, patch(
            "src.api.map_router.get_redis"
        ) as mock_redis, patch(
            "src.api.map_router.MapTileService"
        ) as mock_service_class:
            mock_duckdb.return_value = MagicMock()
            mock_redis.return_value = AsyncMock()

            mock_service = AsyncMock()
            mock_service.get_all_tiles.return_value = mock_map_tile_response
            mock_service_class.return_value = mock_service

            response = client.get("/api/map/tiles")

        assert "application/json" in response.headers["content-type"]

    def test_get_map_tiles_service_unavailable(
        self,
        client: TestClient,
    ) -> None:
        """Returns 503 when service is unavailable."""
        with patch(
            "src.api.map_router.get_duckdb"
        ) as mock_duckdb, patch(
            "src.api.map_router.get_redis"
        ) as mock_redis, patch(
            "src.api.map_router.MapTileService"
        ) as mock_service_class:
            mock_duckdb.return_value = None
            mock_redis.return_value = AsyncMock()

            mock_service = AsyncMock()
            mock_service.get_all_tiles.side_effect = ServiceUnavailableError(
                "MapTileService",
                reason="DuckDB client not initialized",
            )
            mock_service_class.return_value = mock_service

            response = client.get("/api/map/tiles")

        assert response.status_code == status.HTTP_503_SERVICE_UNAVAILABLE

        data = response.json()
        assert data["detail"]["code"] == "SERVICE_UNAVAILABLE"
        assert "MapTileService" in data["detail"]["error"]

    def test_get_map_tiles_internal_error(
        self,
        client: TestClient,
    ) -> None:
        """Returns 500 on unexpected errors."""
        with patch(
            "src.api.map_router.get_duckdb"
        ) as mock_duckdb, patch(
            "src.api.map_router.get_redis"
        ) as mock_redis, patch(
            "src.api.map_router.MapTileService"
        ) as mock_service_class:
            mock_duckdb.return_value = MagicMock()
            mock_redis.return_value = AsyncMock()

            mock_service = AsyncMock()
            mock_service.get_all_tiles.side_effect = RuntimeError("Unexpected error")
            mock_service_class.return_value = mock_service

            response = client.get("/api/map/tiles")

        assert response.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR

        data = response.json()
        assert data["detail"]["code"] == "INTERNAL_ERROR"

    def test_get_map_tiles_redis_unavailable(
        self,
        client: TestClient,
        mock_map_tile_response: MapTileResponse,
    ) -> None:
        """Works when Redis is unavailable."""
        with patch(
            "src.api.map_router.get_duckdb"
        ) as mock_duckdb, patch(
            "src.api.map_router.get_redis"
        ) as mock_redis, patch(
            "src.api.map_router.MapTileService"
        ) as mock_service_class:
            mock_duckdb.return_value = MagicMock()
            mock_redis.side_effect = Exception("Redis unavailable")

            mock_service = AsyncMock()
            mock_service.get_all_tiles.return_value = mock_map_tile_response
            mock_service_class.return_value = mock_service

            response = client.get("/api/map/tiles")

        assert response.status_code == status.HTTP_200_OK


class TestGeoJSONResponseStructure:
    """Tests for GeoJSON response compliance (AC: #2, #3)."""

    def test_response_has_type_feature_collection(
        self,
        client: TestClient,
        mock_map_tile_response: MapTileResponse,
    ) -> None:
        """Response type is FeatureCollection."""
        with patch(
            "src.api.map_router.get_duckdb"
        ) as mock_duckdb, patch(
            "src.api.map_router.get_redis"
        ) as mock_redis, patch(
            "src.api.map_router.MapTileService"
        ) as mock_service_class:
            mock_duckdb.return_value = MagicMock()
            mock_redis.return_value = AsyncMock()

            mock_service = AsyncMock()
            mock_service.get_all_tiles.return_value = mock_map_tile_response
            mock_service_class.return_value = mock_service

            response = client.get("/api/map/tiles")

        data = response.json()
        assert data["type"] == "FeatureCollection"

    def test_features_have_required_properties(
        self,
        client: TestClient,
        mock_map_tile_response: MapTileResponse,
    ) -> None:
        """Each feature has required properties."""
        with patch(
            "src.api.map_router.get_duckdb"
        ) as mock_duckdb, patch(
            "src.api.map_router.get_redis"
        ) as mock_redis, patch(
            "src.api.map_router.MapTileService"
        ) as mock_service_class:
            mock_duckdb.return_value = MagicMock()
            mock_redis.return_value = AsyncMock()

            mock_service = AsyncMock()
            mock_service.get_all_tiles.return_value = mock_map_tile_response
            mock_service_class.return_value = mock_service

            response = client.get("/api/map/tiles")

        data = response.json()
        required_props = ["lsoa_code", "market_heat", "predicted_price", "signal"]

        for feature in data["features"]:
            assert feature["type"] == "Feature"
            assert "properties" in feature
            for prop in required_props:
                assert prop in feature["properties"]

    def test_signal_values_are_valid(
        self,
        client: TestClient,
        mock_map_tile_response: MapTileResponse,
    ) -> None:
        """Signal values are from valid enum."""
        valid_signals = {"STRONG_BUY", "BUY", "HOLD", "AVOID", "SELL", "FILTERED"}

        with patch(
            "src.api.map_router.get_duckdb"
        ) as mock_duckdb, patch(
            "src.api.map_router.get_redis"
        ) as mock_redis, patch(
            "src.api.map_router.MapTileService"
        ) as mock_service_class:
            mock_duckdb.return_value = MagicMock()
            mock_redis.return_value = AsyncMock()

            mock_service = AsyncMock()
            mock_service.get_all_tiles.return_value = mock_map_tile_response
            mock_service_class.return_value = mock_service

            response = client.get("/api/map/tiles")

        data = response.json()
        for feature in data["features"]:
            assert feature["properties"]["signal"] in valid_signals


class TestOpenAPIDocumentation:
    """Tests for OpenAPI documentation."""

    def test_endpoint_in_openapi_schema(self, client: TestClient) -> None:
        """Endpoint is documented in OpenAPI schema."""
        response = client.get("/openapi.json")
        schema = response.json()

        assert "/api/map/tiles" in schema["paths"]
        assert "get" in schema["paths"]["/api/map/tiles"]

    def test_endpoint_has_summary(self, client: TestClient) -> None:
        """Endpoint has summary in OpenAPI."""
        response = client.get("/openapi.json")
        schema = response.json()

        endpoint = schema["paths"]["/api/map/tiles"]["get"]
        assert "summary" in endpoint
        assert endpoint["summary"]

    def test_endpoint_has_description(self, client: TestClient) -> None:
        """Endpoint has description in OpenAPI."""
        response = client.get("/openapi.json")
        schema = response.json()

        endpoint = schema["paths"]["/api/map/tiles"]["get"]
        assert "description" in endpoint
        assert endpoint["description"]

    def test_endpoint_tags(self, client: TestClient) -> None:
        """Endpoint is tagged with 'map'."""
        response = client.get("/openapi.json")
        schema = response.json()

        endpoint = schema["paths"]["/api/map/tiles"]["get"]
        assert "tags" in endpoint
        assert "map" in endpoint["tags"]


class TestEmptyResponse:
    """Tests for empty data scenarios."""

    def test_get_map_tiles_empty_features(
        self,
        client: TestClient,
    ) -> None:
        """Returns empty FeatureCollection when no data."""
        empty_response = MapTileResponse(features=[])

        with patch(
            "src.api.map_router.get_duckdb"
        ) as mock_duckdb, patch(
            "src.api.map_router.get_redis"
        ) as mock_redis, patch(
            "src.api.map_router.MapTileService"
        ) as mock_service_class:
            mock_duckdb.return_value = MagicMock()
            mock_redis.return_value = AsyncMock()

            mock_service = AsyncMock()
            mock_service.get_all_tiles.return_value = empty_response
            mock_service_class.return_value = mock_service

            response = client.get("/api/map/tiles")

        assert response.status_code == status.HTTP_200_OK

        data = response.json()
        assert data["type"] == "FeatureCollection"
        assert data["features"] == []

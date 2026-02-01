"""Tests for health check endpoint."""

import asyncio
import time
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.api.health_router import (
    HealthResponse,
    check_redis_health,
    determine_status,
    router,
)


@pytest.fixture
def app():
    """Create test FastAPI app with health router."""
    test_app = FastAPI()
    test_app.include_router(router)
    return test_app


@pytest.fixture
def client(app):
    """Create test client."""
    return TestClient(app)


@pytest.fixture
def mock_model_loader():
    """Create mock ModelLoader."""
    loader = MagicMock()
    loader.is_loaded.return_value = True
    return loader


@pytest.fixture
def mock_duckdb_client():
    """Create mock DuckDBClient."""
    client = MagicMock()
    client.is_healthy.return_value = True
    return client


class TestHealthResponse:
    """Test HealthResponse Pydantic model."""

    def test_healthy_response(self):
        """Should create healthy response."""
        response = HealthResponse(
            status="healthy",
            model_loaded=True,
            duckdb_healthy=True,
            redis_connected=True,
        )
        assert response.status == "healthy"
        assert response.model_loaded is True
        assert response.duckdb_healthy is True
        assert response.redis_connected is True

    def test_degraded_response(self):
        """Should create degraded response."""
        response = HealthResponse(
            status="degraded",
            model_loaded=False,
            duckdb_healthy=True,
            redis_connected=True,
        )
        assert response.status == "degraded"

    def test_unhealthy_response(self):
        """Should create unhealthy response."""
        response = HealthResponse(
            status="unhealthy",
            model_loaded=False,
            duckdb_healthy=False,
            redis_connected=False,
        )
        assert response.status == "unhealthy"

    def test_invalid_status_raises(self):
        """Should reject invalid status values."""
        with pytest.raises(ValueError):
            HealthResponse(
                status="invalid",
                model_loaded=True,
                duckdb_healthy=True,
                redis_connected=True,
            )


class TestDetermineStatus:
    """Test status determination logic."""

    def test_all_healthy(self):
        """All components healthy should return 'healthy'."""
        assert determine_status(True, True, True) == "healthy"

    def test_model_not_loaded(self):
        """Model not loaded should return 'degraded'."""
        assert determine_status(False, True, True) == "degraded"

    def test_duckdb_unhealthy(self):
        """DuckDB unhealthy should return 'degraded'."""
        assert determine_status(True, False, True) == "degraded"

    def test_redis_disconnected(self):
        """Redis disconnected should return 'degraded'."""
        assert determine_status(True, True, False) == "degraded"

    def test_only_model_loaded(self):
        """Only model loaded should return 'degraded'."""
        assert determine_status(True, False, False) == "degraded"

    def test_only_duckdb_healthy(self):
        """Only DuckDB healthy should return 'degraded'."""
        assert determine_status(False, True, False) == "degraded"

    def test_only_redis_connected(self):
        """Only Redis connected should return 'degraded'."""
        assert determine_status(False, False, True) == "degraded"

    def test_all_down(self):
        """All components down should return 'unhealthy'."""
        assert determine_status(False, False, False) == "unhealthy"


class TestCheckRedisHealth:
    """Test Redis health check function."""

    @pytest.mark.asyncio
    async def test_redis_healthy(self):
        """Should return True when Redis responds."""
        mock_redis = AsyncMock()
        mock_redis.ping.return_value = True

        with patch("src.api.health_router.get_redis", return_value=mock_redis):
            result = await check_redis_health()
            assert result is True

    @pytest.mark.asyncio
    async def test_redis_connection_error(self):
        """Should return False when Redis connection fails."""
        with patch(
            "src.api.health_router.get_redis",
            side_effect=ConnectionError("Connection refused"),
        ):
            result = await check_redis_health()
            assert result is False

    @pytest.mark.asyncio
    async def test_redis_timeout(self):
        """Should return False when Redis times out."""

        async def slow_ping():
            await asyncio.sleep(1)  # Longer than timeout
            return True

        mock_redis = AsyncMock()
        mock_redis.ping = slow_ping

        with patch("src.api.health_router.get_redis", return_value=mock_redis):
            result = await check_redis_health()
            assert result is False

    @pytest.mark.asyncio
    async def test_redis_exception(self):
        """Should return False on any exception."""
        mock_redis = AsyncMock()
        mock_redis.ping.side_effect = Exception("Unexpected error")

        with patch("src.api.health_router.get_redis", return_value=mock_redis):
            result = await check_redis_health()
            assert result is False


class TestHealthEndpoint:
    """Test /health endpoint integration."""

    def test_healthy_status_all_services_up(
        self, app, client, mock_model_loader, mock_duckdb_client
    ):
        """Should return healthy when all services are up."""
        app.state.model_loader = mock_model_loader
        app.state.duckdb = mock_duckdb_client

        mock_redis = AsyncMock()
        mock_redis.ping.return_value = True

        with patch("src.api.health_router.get_redis", return_value=mock_redis):
            response = client.get("/health")

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert data["model_loaded"] is True
        assert data["duckdb_healthy"] is True
        assert data["redis_connected"] is True

    def test_degraded_status_model_not_loaded(
        self, app, client, mock_duckdb_client
    ):
        """Should return degraded when model not loaded."""
        mock_loader = MagicMock()
        mock_loader.is_loaded.return_value = False
        app.state.model_loader = mock_loader
        app.state.duckdb = mock_duckdb_client

        mock_redis = AsyncMock()
        mock_redis.ping.return_value = True

        with patch("src.api.health_router.get_redis", return_value=mock_redis):
            response = client.get("/health")

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "degraded"
        assert data["model_loaded"] is False

    def test_degraded_status_duckdb_unhealthy(
        self, app, client, mock_model_loader
    ):
        """Should return degraded when DuckDB is unhealthy."""
        app.state.model_loader = mock_model_loader
        mock_duckdb = MagicMock()
        mock_duckdb.is_healthy.return_value = False
        app.state.duckdb = mock_duckdb

        mock_redis = AsyncMock()
        mock_redis.ping.return_value = True

        with patch("src.api.health_router.get_redis", return_value=mock_redis):
            response = client.get("/health")

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "degraded"
        assert data["duckdb_healthy"] is False

    def test_degraded_status_redis_unavailable(
        self, app, client, mock_model_loader, mock_duckdb_client
    ):
        """Should return degraded when Redis is unavailable."""
        app.state.model_loader = mock_model_loader
        app.state.duckdb = mock_duckdb_client

        with patch(
            "src.api.health_router.get_redis",
            side_effect=ConnectionError("Connection refused"),
        ):
            response = client.get("/health")

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "degraded"
        assert data["redis_connected"] is False

    def test_unhealthy_status_all_services_down(self, app, client):
        """Should return unhealthy when all services are down."""
        mock_loader = MagicMock()
        mock_loader.is_loaded.return_value = False
        app.state.model_loader = mock_loader

        mock_duckdb = MagicMock()
        mock_duckdb.is_healthy.return_value = False
        app.state.duckdb = mock_duckdb

        with patch(
            "src.api.health_router.get_redis",
            side_effect=ConnectionError("Connection refused"),
        ):
            response = client.get("/health")

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "unhealthy"
        assert data["model_loaded"] is False
        assert data["duckdb_healthy"] is False
        assert data["redis_connected"] is False

    def test_response_time_under_100ms(
        self, app, client, mock_model_loader, mock_duckdb_client
    ):
        """Response time should be under 100ms."""
        app.state.model_loader = mock_model_loader
        app.state.duckdb = mock_duckdb_client

        mock_redis = AsyncMock()
        mock_redis.ping.return_value = True

        with patch("src.api.health_router.get_redis", return_value=mock_redis):
            start = time.time()
            response = client.get("/health")
            elapsed_ms = (time.time() - start) * 1000

        assert response.status_code == 200
        assert elapsed_ms < 100, f"Response took {elapsed_ms:.2f}ms, expected < 100ms"

    def test_no_model_loader_in_state(self, app, client, mock_duckdb_client):
        """Should handle missing model_loader gracefully."""
        app.state.duckdb = mock_duckdb_client
        # No model_loader in state

        mock_redis = AsyncMock()
        mock_redis.ping.return_value = True

        with patch("src.api.health_router.get_redis", return_value=mock_redis):
            response = client.get("/health")

        assert response.status_code == 200
        data = response.json()
        assert data["model_loaded"] is False

    def test_no_duckdb_in_state(self, app, client, mock_model_loader):
        """Should handle missing duckdb gracefully."""
        app.state.model_loader = mock_model_loader
        # No duckdb in state

        mock_redis = AsyncMock()
        mock_redis.ping.return_value = True

        with patch("src.api.health_router.get_redis", return_value=mock_redis):
            response = client.get("/health")

        assert response.status_code == 200
        data = response.json()
        assert data["duckdb_healthy"] is False

    def test_returns_json_content_type(
        self, app, client, mock_model_loader, mock_duckdb_client
    ):
        """Should return application/json content type."""
        app.state.model_loader = mock_model_loader
        app.state.duckdb = mock_duckdb_client

        mock_redis = AsyncMock()
        mock_redis.ping.return_value = True

        with patch("src.api.health_router.get_redis", return_value=mock_redis):
            response = client.get("/health")

        assert response.headers["content-type"] == "application/json"

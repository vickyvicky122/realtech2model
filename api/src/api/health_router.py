"""Health check endpoint router."""

import asyncio
from typing import Literal

from fastapi import APIRouter, Request
from loguru import logger
from pydantic import BaseModel

from src.api.dependencies import get_duckdb, get_model_loader
from src.core.redis import get_redis


class HealthResponse(BaseModel):
    """Response model for health check endpoint."""

    status: Literal["healthy", "degraded", "unhealthy"]
    model_loaded: bool
    duckdb_healthy: bool
    redis_connected: bool


router = APIRouter(tags=["health"])

# Timeout for Redis ping in seconds
REDIS_PING_TIMEOUT = 0.05  # 50ms


async def check_redis_health() -> bool:
    """Check Redis connection with timeout.

    Returns True if Redis is connected and responds to ping within timeout.
    Returns False if Redis is unavailable or times out.
    """
    try:
        redis = await get_redis()
        await asyncio.wait_for(redis.ping(), timeout=REDIS_PING_TIMEOUT)
        return True
    except asyncio.TimeoutError:
        logger.warning("Redis health check timed out")
        return False
    except Exception as e:
        logger.warning("Redis health check failed", error=str(e))
        return False


def determine_status(
    model_loaded: bool,
    duckdb_healthy: bool,
    redis_connected: bool,
) -> Literal["healthy", "degraded", "unhealthy"]:
    """Determine overall health status based on component states.

    Returns:
        - "healthy": All components are operational
        - "degraded": At least one component is operational
        - "unhealthy": No components are operational
    """
    if model_loaded and duckdb_healthy and redis_connected:
        return "healthy"
    elif model_loaded or duckdb_healthy or redis_connected:
        return "degraded"
    else:
        return "unhealthy"


@router.get("/health", response_model=HealthResponse)
async def health(request: Request) -> HealthResponse:
    """Health check endpoint.

    Returns service status including:
    - Overall status: healthy, degraded, or unhealthy
    - Individual component states: model, DuckDB, Redis

    This endpoint is intended for monitoring and load balancer health checks.
    Response time target: < 100ms
    """
    # Get component references
    duckdb_client = get_duckdb(request)
    model_loader = get_model_loader(request)

    # Check component health (non-blocking where possible)
    duckdb_healthy = duckdb_client.is_healthy() if duckdb_client else False
    model_loaded = model_loader.is_loaded() if model_loader else False
    redis_connected = await check_redis_health()

    # Determine overall status
    status = determine_status(model_loaded, duckdb_healthy, redis_connected)

    logger.debug(
        "Health check completed",
        status=status,
        model_loaded=model_loaded,
        duckdb_healthy=duckdb_healthy,
        redis_connected=redis_connected,
    )

    return HealthResponse(
        status=status,
        model_loaded=model_loaded,
        duckdb_healthy=duckdb_healthy,
        redis_connected=redis_connected,
    )

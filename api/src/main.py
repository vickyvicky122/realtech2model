"""FastAPI application entry point."""

from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from loguru import logger
from prometheus_fastapi_instrumentator import Instrumentator

from src.api.routes import api_router
from src.api.health_router import router as health_router
from src.api.middleware.error_handler import register_exception_handlers
from src.core.config import settings
from src.core.logging import setup_logging
from src.core.redis import close_redis, get_redis
from src.spatial.duckdb_client import DuckDBClient
from src.ml.model_loader import ModelLoader
from src.ml.predictor import Predictor


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application lifespan handler."""
    # Startup
    setup_logging()
    logger.info("Starting realtech2 API", app_name=settings.app_name)

    # Initialize Redis connection
    try:
        redis = await get_redis()
        await redis.ping()
        logger.info("Redis connection established")
    except Exception as e:
        logger.warning("Redis connection failed", error=str(e))

    # Initialize DuckDB client with spatial extension
    try:
        duckdb_client = DuckDBClient()
        app.state.duckdb = duckdb_client
        logger.info("DuckDB spatial client initialized")
    except Exception as e:
        logger.error("DuckDB initialization failed", error=str(e))
        app.state.duckdb = None

    # Initialize ML model loader
    model_loader = ModelLoader()
    model_loaded = model_loader.load_latest_model()
    app.state.model_loader = model_loader

    if model_loaded:
        app.state.predictor = Predictor(model_loader)
        logger.info("ML model loaded", **model_loader.get_model_info())
    else:
        app.state.predictor = None
        logger.warning("ML model not loaded - predictions unavailable")

    yield

    # Shutdown
    logger.info("Shutting down realtech2 API")
    await close_redis()


# Note: Dependency functions (get_duckdb, get_predictor, get_model_loader)
# are defined in src/api/dependencies.py to avoid circular imports


app = FastAPI(
    title="realtech2 API",
    description="Spatio-temporal housing market analysis API for London",
    version="0.1.0",
    lifespan=lifespan,
)

# CORS middleware - allow frontend to access API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register global exception handlers
register_exception_handlers(app)

# Prometheus metrics
Instrumentator().instrument(app).expose(app)

# Include routers
app.include_router(health_router)  # Health endpoint at root level (no prefix)
app.include_router(api_router, prefix=settings.api_prefix)

"""FastAPI dependency injection functions.

These are separated from main.py to avoid circular imports with routers.
"""

from fastapi import Request

from src.ml.model_loader import ModelLoader
from src.ml.predictor import Predictor
from src.spatial.duckdb_client import DuckDBClient


def get_duckdb(request: Request) -> DuckDBClient | None:
    """Dependency to get DuckDB client from app state."""
    return getattr(request.app.state, "duckdb", None)


def get_predictor(request: Request) -> Predictor | None:
    """Dependency to get Predictor from app state."""
    return getattr(request.app.state, "predictor", None)


def get_model_loader(request: Request) -> ModelLoader | None:
    """Dependency to get ModelLoader from app state."""
    return getattr(request.app.state, "model_loader", None)

"""Spatial data layer for realtech2 API.

This module provides DuckDB-based spatial querying for GeoParquet files
and London coordinate validation.
"""

from src.spatial.duckdb_client import DuckDBClient
from src.spatial.boundaries import validate_london_bounds, LONDON_BOUNDS

__all__ = ["DuckDBClient", "validate_london_bounds", "LONDON_BOUNDS"]

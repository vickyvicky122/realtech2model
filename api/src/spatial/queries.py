"""SQL query templates for spatial data operations.

All queries are designed to work with GeoParquet files containing
LSOA prediction data.
"""

import os
import re
import pandas as pd
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from src.spatial.duckdb_client import DuckDBClient


# Default path pattern for prediction data - configurable via PREDICTIONS_PATH env var
DEFAULT_PREDICTIONS_PATH = os.getenv("PREDICTIONS_PATH", "data/predictions/*.parquet")

# Pattern for valid parquet file paths (alphanumeric, slashes, underscores, hyphens, dots, asterisks)
VALID_PATH_PATTERN = re.compile(r"^[a-zA-Z0-9/_\-.*]+\.parquet$")


def _validate_path(path: str) -> str:
    """Validate and sanitize a file path for use in SQL queries.

    Args:
        path: File path to validate.

    Returns:
        The validated path.

    Raises:
        ValueError: If path contains invalid characters.
    """
    if not VALID_PATH_PATTERN.match(path):
        raise ValueError(
            f"Invalid path format: {path}. "
            "Path must contain only alphanumeric characters, slashes, "
            "underscores, hyphens, dots, asterisks, and end with .parquet"
        )
    # Additional check for path traversal
    if ".." in path:
        raise ValueError(f"Path traversal not allowed: {path}")
    return path


def get_lsoa_by_coordinates(
    client: "DuckDBClient",
    lng: float,
    lat: float,
    predictions_path: str = DEFAULT_PREDICTIONS_PATH,
) -> pd.DataFrame:
    """Find LSOA containing the given coordinates.

    Args:
        client: DuckDB client instance.
        lng: Longitude (x-coordinate).
        lat: Latitude (y-coordinate).
        predictions_path: Path pattern to parquet files.

    Returns:
        DataFrame with LSOA data, empty if no match found.

    Raises:
        ValueError: If predictions_path contains invalid characters.
    """
    safe_path = _validate_path(predictions_path)
    sql = f"""
    SELECT *
    FROM read_parquet('{safe_path}')
    WHERE ST_Contains(geometry, ST_Point($lng, $lat))
    LIMIT 1
    """
    return client.query(sql, {"lng": lng, "lat": lat})


def get_lsoa_summary(
    client: "DuckDBClient",
    lsoa_code: str,
    predictions_path: str = DEFAULT_PREDICTIONS_PATH,
) -> pd.DataFrame:
    """Get pre-computed summary for an LSOA.

    Args:
        client: DuckDB client instance.
        lsoa_code: LSOA code to look up (e.g., "E01000001").
        predictions_path: Path pattern to parquet files.

    Returns:
        DataFrame with LSOA summary data, empty if not found.

    Raises:
        ValueError: If predictions_path contains invalid characters.
    """
    safe_path = _validate_path(predictions_path)
    sql = f"""
    SELECT
        lsoa_code,
        predicted_price,
        confidence_interval_lower,
        confidence_interval_upper,
        confidence,
        compartment,
        transition_prob,
        yield_pct,
        anomaly_score,
        signal
    FROM read_parquet('{safe_path}')
    WHERE lsoa_code = $lsoa_code
    """
    return client.query(sql, {"lsoa_code": lsoa_code})


def get_all_lsoa_summaries(
    client: "DuckDBClient",
    predictions_path: str = DEFAULT_PREDICTIONS_PATH,
) -> pd.DataFrame:
    """Get all LSOA summaries for map tile data.

    Returns lightweight summary data suitable for map visualization.

    Args:
        client: DuckDB client instance.
        predictions_path: Path pattern to parquet files.

    Returns:
        DataFrame with all LSOA summaries.

    Raises:
        ValueError: If predictions_path contains invalid characters.
    """
    safe_path = _validate_path(predictions_path)
    sql = f"""
    SELECT
        lsoa_code,
        predicted_price,
        confidence,
        compartment,
        signal,
        ST_AsGeoJSON(geometry) as geometry_geojson
    FROM read_parquet('{safe_path}')
    """
    return client.query(sql)


def get_lsoa_count(
    client: "DuckDBClient",
    predictions_path: str = DEFAULT_PREDICTIONS_PATH,
) -> int:
    """Get total count of LSOAs in the dataset.

    Args:
        client: DuckDB client instance.
        predictions_path: Path pattern to parquet files.

    Returns:
        Number of LSOAs in the dataset.

    Raises:
        ValueError: If predictions_path contains invalid characters.
    """
    safe_path = _validate_path(predictions_path)
    sql = f"""
    SELECT COUNT(*) as count
    FROM read_parquet('{safe_path}')
    """
    result = client.query(sql)
    return int(result["count"].iloc[0]) if len(result) > 0 else 0


def get_lsoa_compartment(
    client: "DuckDBClient",
    lsoa_code: str,
    predictions_path: str = DEFAULT_PREDICTIONS_PATH,
) -> pd.DataFrame:
    """Get SIR compartment data for an LSOA.

    Args:
        client: DuckDB client instance.
        lsoa_code: LSOA code to look up (e.g., "E01000001").
        predictions_path: Path pattern to parquet files.

    Returns:
        DataFrame with compartment and transition_prob, empty if not found.

    Raises:
        ValueError: If predictions_path contains invalid characters.
    """
    safe_path = _validate_path(predictions_path)
    sql = f"""
    SELECT
        lsoa_code,
        compartment,
        transition_prob
    FROM read_parquet('{safe_path}')
    WHERE lsoa_code = $lsoa_code
    """
    return client.query(sql, {"lsoa_code": lsoa_code})


def get_lsoa_metrics(
    client: "DuckDBClient",
    lsoa_code: str,
    predictions_path: str = DEFAULT_PREDICTIONS_PATH,
) -> pd.DataFrame:
    """Get market metrics data for an LSOA.

    Args:
        client: DuckDB client instance.
        lsoa_code: LSOA code to look up (e.g., "E01000001").
        predictions_path: Path pattern to parquet files.

    Returns:
        DataFrame with yield_pct and anomaly_score, empty if not found.

    Raises:
        ValueError: If predictions_path contains invalid characters.
    """
    safe_path = _validate_path(predictions_path)
    sql = f"""
    SELECT
        lsoa_code,
        yield_pct,
        anomaly_score
    FROM read_parquet('{safe_path}')
    WHERE lsoa_code = $lsoa_code
    """
    return client.query(sql, {"lsoa_code": lsoa_code})


def get_lsoa_signal_data(
    client: "DuckDBClient",
    lsoa_code: str,
    predictions_path: str = DEFAULT_PREDICTIONS_PATH,
) -> pd.DataFrame:
    """Get all data needed for investment signal calculation.

    Args:
        client: DuckDB client instance.
        lsoa_code: LSOA code to look up (e.g., "E01000001").
        predictions_path: Path pattern to parquet files.

    Returns:
        DataFrame with compartment, transition_prob, yield_pct,
        anomaly_score, and confidence. Empty if not found.

    Raises:
        ValueError: If predictions_path contains invalid characters.
    """
    safe_path = _validate_path(predictions_path)
    sql = f"""
    SELECT
        lsoa_code,
        compartment,
        transition_prob,
        yield_pct,
        anomaly_score,
        confidence
    FROM read_parquet('{safe_path}')
    WHERE lsoa_code = $lsoa_code
    """
    return client.query(sql, {"lsoa_code": lsoa_code})


def get_map_tile_data(
    client: "DuckDBClient",
    predictions_path: str = DEFAULT_PREDICTIONS_PATH,
) -> pd.DataFrame:
    """Get lightweight LSOA data for map tile visualization.

    Returns market heat and signal data for all LSOAs.
    Does not include geometry (served via Mapbox vector tiles).

    Args:
        client: DuckDB client instance.
        predictions_path: Path pattern to parquet files.

    Returns:
        DataFrame with lsoa_code, market_heat, predicted_price, signal.

    Raises:
        ValueError: If predictions_path contains invalid characters.
    """
    safe_path = _validate_path(predictions_path)
    # market_heat is derived from anomaly_score if not present
    # anomaly_score range is typically -50 to +50, scale to -100 to +100
    sql = f"""
    SELECT
        lsoa_code,
        COALESCE(market_heat, anomaly_score * 2) as market_heat,
        predicted_price,
        signal
    FROM read_parquet('{safe_path}')
    """
    return client.query(sql)


def get_lsoa_full_summary(
    client: "DuckDBClient",
    lsoa_code: str,
    predictions_path: str = DEFAULT_PREDICTIONS_PATH,
) -> pd.DataFrame:
    """Get complete LSOA summary data for the API endpoint.

    Args:
        client: DuckDB client instance.
        lsoa_code: LSOA code to look up (e.g., "E01000001").
        predictions_path: Path pattern to parquet files.

    Returns:
        DataFrame with all fields for LsoaSummaryResponse. Empty if not found.

    Raises:
        ValueError: If predictions_path contains invalid characters.
    """
    safe_path = _validate_path(predictions_path)
    sql = f"""
    SELECT
        lsoa_code,
        predicted_price,
        confidence_interval_lower,
        confidence_interval_upper,
        confidence,
        compartment,
        transition_prob,
        yield_pct,
        anomaly_score,
        signal
    FROM read_parquet('{safe_path}')
    WHERE lsoa_code = $lsoa_code
    """
    return client.query(sql, {"lsoa_code": lsoa_code})

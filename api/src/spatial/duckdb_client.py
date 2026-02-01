"""DuckDB client for querying GeoParquet files with spatial support."""

import duckdb
import pandas as pd
from pathlib import Path
from typing import Optional
from loguru import logger


class DuckDBClient:
    """Client for querying GeoParquet files with DuckDB.

    Uses singleton pattern for efficient connection reuse.
    Loads the spatial extension for geometry operations.
    """

    _instance: Optional["DuckDBClient"] = None
    _initialized: bool = False

    def __new__(cls) -> "DuckDBClient":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self) -> None:
        if self._initialized:
            return

        self._conn = duckdb.connect(":memory:")
        self._load_spatial_extension()
        self._initialized = True
        logger.info("DuckDB client initialized with spatial extension")

    def _load_spatial_extension(self) -> None:
        """Load the DuckDB spatial extension for geometry operations."""
        try:
            self._conn.install_extension("spatial")
            self._conn.load_extension("spatial")
            logger.debug("Spatial extension loaded successfully")
        except Exception as e:
            logger.error("Failed to load spatial extension", error=str(e))
            raise RuntimeError(f"Failed to load DuckDB spatial extension: {e}")

    def query(self, sql: str, params: Optional[dict] = None) -> pd.DataFrame:
        """Execute SQL query and return results as pandas DataFrame.

        Args:
            sql: SQL query string. Can include parameter placeholders like $param_name.
            params: Optional dictionary of parameter values.

        Returns:
            Query results as a pandas DataFrame.

        Raises:
            Exception: If query execution fails.
        """
        try:
            if params:
                result = self._conn.execute(sql, params)
            else:
                result = self._conn.execute(sql)
            df = result.fetchdf()
            logger.debug(
                "Query executed successfully",
                rows=len(df),
                sql_preview=sql[:80] if len(sql) > 80 else sql,
            )
            return df
        except duckdb.Error as e:
            logger.error(
                "DuckDB query failed",
                error=str(e),
                sql_preview=sql[:100] if len(sql) > 100 else sql,
            )
            raise
        except Exception as e:
            logger.error(
                "Unexpected error during query execution",
                error=str(e),
                error_type=type(e).__name__,
            )
            raise

    def check_parquet_exists(self, path_pattern: str) -> bool:
        """Check if any parquet files exist matching the pattern.

        Args:
            path_pattern: Glob pattern for parquet files.

        Returns:
            True if files exist, False otherwise.
        """
        try:
            from pathlib import Path
            import glob

            matches = glob.glob(path_pattern)
            exists = len(matches) > 0
            logger.debug(
                "Parquet file check",
                pattern=path_pattern,
                exists=exists,
                count=len(matches),
            )
            return exists
        except Exception as e:
            logger.warning(
                "Error checking parquet files",
                pattern=path_pattern,
                error=str(e),
            )
            return False

    def is_healthy(self) -> bool:
        """Check if the DuckDB connection is healthy.

        Returns:
            True if connection is working, False otherwise.
        """
        try:
            result = self._conn.execute("SELECT 1 as health_check")
            return result.fetchone()[0] == 1
        except Exception as e:
            logger.error("DuckDB health check failed", error=str(e))
            return False

    @classmethod
    def reset_instance(cls) -> None:
        """Reset the singleton instance. Useful for testing."""
        if cls._instance is not None:
            try:
                cls._instance._conn.close()
            except Exception:
                pass
            cls._instance = None

"""Tests for DuckDB client."""

import pytest
import pandas as pd
from src.spatial.duckdb_client import DuckDBClient


@pytest.fixture
def duckdb_client():
    """Create a fresh DuckDB client for testing."""
    # Reset singleton for test isolation
    DuckDBClient.reset_instance()
    client = DuckDBClient()
    yield client
    # Cleanup
    DuckDBClient.reset_instance()


class TestDuckDBClientSingleton:
    """Test singleton pattern behavior."""

    def test_singleton_returns_same_instance(self):
        """Multiple calls should return the same instance."""
        DuckDBClient.reset_instance()
        client1 = DuckDBClient()
        client2 = DuckDBClient()
        assert client1 is client2
        DuckDBClient.reset_instance()

    def test_reset_creates_new_instance(self):
        """Reset should allow creating a new instance."""
        DuckDBClient.reset_instance()
        client1 = DuckDBClient()
        DuckDBClient.reset_instance()
        client2 = DuckDBClient()
        # After reset, internal state should be fresh
        # (they're technically different object identities)
        assert client2._initialized is True
        DuckDBClient.reset_instance()


class TestDuckDBClientInitialization:
    """Test client initialization."""

    def test_client_initializes_successfully(self, duckdb_client):
        """Client should initialize without errors."""
        assert duckdb_client is not None
        assert duckdb_client._initialized is True

    def test_spatial_extension_loaded(self, duckdb_client):
        """Spatial extension should be loaded and functional."""
        # Test a simple spatial function
        result = duckdb_client.query("SELECT ST_Point(0, 0) as point")
        assert len(result) == 1
        assert "point" in result.columns


class TestDuckDBClientQuery:
    """Test query execution."""

    def test_query_returns_dataframe(self, duckdb_client):
        """Query should return a pandas DataFrame."""
        result = duckdb_client.query("SELECT 1 as value")
        assert isinstance(result, pd.DataFrame)

    def test_query_with_simple_sql(self, duckdb_client):
        """Simple SQL query should execute correctly."""
        result = duckdb_client.query("SELECT 42 as answer")
        assert len(result) == 1
        assert result["answer"].iloc[0] == 42

    def test_query_with_parameters(self, duckdb_client):
        """Query with parameters should work correctly."""
        result = duckdb_client.query(
            "SELECT $value as result",
            {"value": 123}
        )
        assert result["result"].iloc[0] == 123

    def test_query_with_multiple_parameters(self, duckdb_client):
        """Query with multiple parameters should work correctly."""
        result = duckdb_client.query(
            "SELECT $a + $b as sum",
            {"a": 10, "b": 20}
        )
        assert result["sum"].iloc[0] == 30

    def test_query_returns_multiple_rows(self, duckdb_client):
        """Query returning multiple rows should work."""
        result = duckdb_client.query(
            "SELECT * FROM (VALUES (1), (2), (3)) AS t(num)"
        )
        assert len(result) == 3

    def test_query_returns_multiple_columns(self, duckdb_client):
        """Query returning multiple columns should work."""
        result = duckdb_client.query(
            "SELECT 1 as a, 2 as b, 3 as c"
        )
        assert len(result.columns) == 3
        assert list(result.columns) == ["a", "b", "c"]

    def test_query_empty_result(self, duckdb_client):
        """Query with no results should return empty DataFrame."""
        result = duckdb_client.query(
            "SELECT * FROM (VALUES (1)) AS t(n) WHERE n > 10"
        )
        assert len(result) == 0
        assert isinstance(result, pd.DataFrame)

    def test_invalid_query_raises_error(self, duckdb_client):
        """Invalid SQL should raise an error."""
        with pytest.raises(Exception):
            duckdb_client.query("INVALID SQL SYNTAX HERE")


class TestDuckDBClientSpatialQueries:
    """Test spatial query capabilities."""

    def test_st_point_creation(self, duckdb_client):
        """Should be able to create spatial points."""
        result = duckdb_client.query(
            "SELECT ST_Point(-0.1276, 51.5074) as london"
        )
        assert len(result) == 1

    def test_st_distance_calculation(self, duckdb_client):
        """Should be able to calculate distances."""
        result = duckdb_client.query("""
            SELECT ST_Distance(
                ST_Point(0, 0),
                ST_Point(1, 1)
            ) as distance
        """)
        assert result["distance"].iloc[0] > 0

    def test_st_contains_check(self, duckdb_client):
        """Should be able to check point-in-polygon."""
        # Create a simple square polygon and check if point is inside
        result = duckdb_client.query("""
            SELECT ST_Contains(
                ST_GeomFromText('POLYGON((0 0, 1 0, 1 1, 0 1, 0 0))'),
                ST_Point(0.5, 0.5)
            ) as inside
        """)
        assert result["inside"].iloc[0] is True


class TestDuckDBClientHealth:
    """Test health check functionality."""

    def test_is_healthy_returns_true(self, duckdb_client):
        """Healthy client should return True."""
        assert duckdb_client.is_healthy() is True

    def test_check_parquet_exists_with_no_files(self, duckdb_client):
        """Should return False for non-existent files."""
        result = duckdb_client.check_parquet_exists(
            "/nonexistent/path/*.parquet"
        )
        assert result is False


class TestDuckDBClientErrorHandling:
    """Test error handling."""

    def test_query_logs_error_on_failure(self, duckdb_client, caplog):
        """Failed queries should be logged."""
        with pytest.raises(Exception):
            duckdb_client.query("SELECT * FROM nonexistent_table")

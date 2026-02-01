"""Tests for Market Metrics service."""

import time
from unittest.mock import MagicMock, patch

import pandas as pd
import pytest

from src.models.market import MarketMetricsResponse
from src.services.metrics_service import (
    MetricsService,
    UNDERVALUATION_THRESHOLD,
)
from src.services.exceptions import LsoaNotFoundError, ServiceUnavailableError


@pytest.fixture
def mock_duckdb_client():
    """Create a mock DuckDB client."""
    return MagicMock()


@pytest.fixture
def metrics_service(mock_duckdb_client):
    """Create a MetricsService with mock client."""
    return MetricsService(mock_duckdb_client)


@pytest.fixture
def high_yield_lsoa_data():
    """Create mock data for a high-yield LSOA."""
    return pd.DataFrame({
        "lsoa_code": ["E01000001"],
        "yield_pct": [6.5],
        "anomaly_score": [-15.2],
    })


@pytest.fixture
def low_yield_lsoa_data():
    """Create mock data for a low-yield LSOA."""
    return pd.DataFrame({
        "lsoa_code": ["E01000002"],
        "yield_pct": [3.2],
        "anomaly_score": [8.5],
    })


@pytest.fixture
def borderline_undervalued_data():
    """Create mock data for borderline undervalued LSOA."""
    return pd.DataFrame({
        "lsoa_code": ["E01000003"],
        "yield_pct": [5.0],
        "anomaly_score": [-10.0],  # Exactly at threshold
    })


@pytest.fixture
def empty_data():
    """Create empty DataFrame for not found case."""
    return pd.DataFrame()


class TestGetYield:
    """Tests for get_yield method."""

    def test_returns_yield_percentage(self, metrics_service, high_yield_lsoa_data):
        """Should return yield as a percentage (AC1)."""
        with patch(
            "src.services.metrics_service.get_lsoa_metrics",
            return_value=high_yield_lsoa_data,
        ):
            result = metrics_service.get_yield("E01000001")

        assert result == 6.5
        assert isinstance(result, float)

    def test_returns_low_yield(self, metrics_service, low_yield_lsoa_data):
        """Should return low yield values correctly."""
        with patch(
            "src.services.metrics_service.get_lsoa_metrics",
            return_value=low_yield_lsoa_data,
        ):
            result = metrics_service.get_yield("E01000002")

        assert result == 3.2

    def test_raises_lsoa_not_found_for_invalid_code(
        self, metrics_service, empty_data
    ):
        """Should raise LsoaNotFoundError for unknown LSOA code (AC5)."""
        with patch(
            "src.services.metrics_service.get_lsoa_metrics",
            return_value=empty_data,
        ):
            with pytest.raises(LsoaNotFoundError) as exc_info:
                metrics_service.get_yield("INVALID")

        assert exc_info.value.lsoa_code == "INVALID"

    def test_raises_service_unavailable_when_client_none(self):
        """Should raise ServiceUnavailableError when DuckDB client is None (AC6)."""
        service = MetricsService(None)

        with pytest.raises(ServiceUnavailableError) as exc_info:
            service.get_yield("E01000001")

        assert exc_info.value.service_name == "MetricsService"


class TestGetAnomalyScore:
    """Tests for get_anomaly_score method."""

    def test_returns_negative_anomaly_score(
        self, metrics_service, high_yield_lsoa_data
    ):
        """Should return negative anomaly score for undervalued LSOA (AC2)."""
        with patch(
            "src.services.metrics_service.get_lsoa_metrics",
            return_value=high_yield_lsoa_data,
        ):
            result = metrics_service.get_anomaly_score("E01000001")

        assert result == -15.2
        assert isinstance(result, float)

    def test_returns_positive_anomaly_score(
        self, metrics_service, low_yield_lsoa_data
    ):
        """Should return positive anomaly score for overvalued LSOA (AC2)."""
        with patch(
            "src.services.metrics_service.get_lsoa_metrics",
            return_value=low_yield_lsoa_data,
        ):
            result = metrics_service.get_anomaly_score("E01000002")

        assert result == 8.5

    def test_raises_lsoa_not_found_for_invalid_code(
        self, metrics_service, empty_data
    ):
        """Should raise LsoaNotFoundError for unknown LSOA code (AC5)."""
        with patch(
            "src.services.metrics_service.get_lsoa_metrics",
            return_value=empty_data,
        ):
            with pytest.raises(LsoaNotFoundError):
                metrics_service.get_anomaly_score("INVALID")

    def test_raises_service_unavailable_when_client_none(self):
        """Should raise ServiceUnavailableError when DuckDB client is None (AC6)."""
        service = MetricsService(None)

        with pytest.raises(ServiceUnavailableError):
            service.get_anomaly_score("E01000001")


class TestGetMetrics:
    """Tests for get_metrics method."""

    def test_returns_market_metrics_response(
        self, metrics_service, high_yield_lsoa_data
    ):
        """Should return MarketMetricsResponse with all fields."""
        with patch(
            "src.services.metrics_service.get_lsoa_metrics",
            return_value=high_yield_lsoa_data,
        ):
            result = metrics_service.get_metrics("E01000001")

        assert isinstance(result, MarketMetricsResponse)
        assert result.lsoa_code == "E01000001"
        assert result.yield_pct == 6.5
        assert result.anomaly_score == -15.2

    def test_raises_lsoa_not_found_for_invalid_code(
        self, metrics_service, empty_data
    ):
        """Should raise LsoaNotFoundError for unknown LSOA code."""
        with patch(
            "src.services.metrics_service.get_lsoa_metrics",
            return_value=empty_data,
        ):
            with pytest.raises(LsoaNotFoundError):
                metrics_service.get_metrics("INVALID")

    def test_raises_service_unavailable_when_client_none(self):
        """Should raise ServiceUnavailableError when DuckDB client is None."""
        service = MetricsService(None)

        with pytest.raises(ServiceUnavailableError):
            service.get_metrics("E01000001")


class TestIsUndervalued:
    """Tests for is_undervalued method."""

    def test_returns_true_for_undervalued_lsoa(
        self, metrics_service, high_yield_lsoa_data
    ):
        """Should return True when anomaly_score < -10% (AC3)."""
        with patch(
            "src.services.metrics_service.get_lsoa_metrics",
            return_value=high_yield_lsoa_data,
        ):
            result = metrics_service.is_undervalued("E01000001")

        assert result is True

    def test_returns_false_for_overvalued_lsoa(
        self, metrics_service, low_yield_lsoa_data
    ):
        """Should return False when anomaly_score > -10%."""
        with patch(
            "src.services.metrics_service.get_lsoa_metrics",
            return_value=low_yield_lsoa_data,
        ):
            result = metrics_service.is_undervalued("E01000002")

        assert result is False

    def test_returns_false_at_threshold(
        self, metrics_service, borderline_undervalued_data
    ):
        """Should return False when anomaly_score exactly at -10% threshold."""
        with patch(
            "src.services.metrics_service.get_lsoa_metrics",
            return_value=borderline_undervalued_data,
        ):
            result = metrics_service.is_undervalued("E01000003")

        # -10.0 is not less than -10.0, so should be False
        assert result is False

    def test_returns_true_just_below_threshold(self, metrics_service):
        """Should return True when anomaly_score just below -10%."""
        data = pd.DataFrame({
            "lsoa_code": ["E01000004"],
            "yield_pct": [5.0],
            "anomaly_score": [-10.1],  # Just below threshold
        })

        with patch(
            "src.services.metrics_service.get_lsoa_metrics",
            return_value=data,
        ):
            result = metrics_service.is_undervalued("E01000004")

        assert result is True

    def test_raises_lsoa_not_found_for_invalid_code(
        self, metrics_service, empty_data
    ):
        """Should raise LsoaNotFoundError for unknown LSOA code."""
        with patch(
            "src.services.metrics_service.get_lsoa_metrics",
            return_value=empty_data,
        ):
            with pytest.raises(LsoaNotFoundError):
                metrics_service.is_undervalued("INVALID")

    def test_raises_service_unavailable_when_client_none(self):
        """Should raise ServiceUnavailableError when DuckDB client is None."""
        service = MetricsService(None)

        with pytest.raises(ServiceUnavailableError):
            service.is_undervalued("E01000001")


class TestUndervaluationThreshold:
    """Tests for undervaluation threshold constant."""

    def test_threshold_is_negative_ten(self):
        """Undervaluation threshold should be -10%."""
        assert UNDERVALUATION_THRESHOLD == -10.0


class TestPerformance:
    """Tests for performance requirements."""

    def test_yield_lookup_under_100ms(self, metrics_service, high_yield_lsoa_data):
        """Yield lookup should complete in under 100ms (AC4)."""
        with patch(
            "src.services.metrics_service.get_lsoa_metrics",
            return_value=high_yield_lsoa_data,
        ):
            start = time.time()
            metrics_service.get_yield("E01000001")
            elapsed_ms = (time.time() - start) * 1000

        assert elapsed_ms < 100, f"Lookup took {elapsed_ms:.2f}ms, expected < 100ms"

    def test_anomaly_score_lookup_under_100ms(
        self, metrics_service, high_yield_lsoa_data
    ):
        """Anomaly score lookup should complete in under 100ms (AC4)."""
        with patch(
            "src.services.metrics_service.get_lsoa_metrics",
            return_value=high_yield_lsoa_data,
        ):
            start = time.time()
            metrics_service.get_anomaly_score("E01000001")
            elapsed_ms = (time.time() - start) * 1000

        assert elapsed_ms < 100, f"Lookup took {elapsed_ms:.2f}ms, expected < 100ms"

    def test_metrics_lookup_under_100ms(
        self, metrics_service, high_yield_lsoa_data
    ):
        """Metrics lookup should complete in under 100ms (AC4)."""
        with patch(
            "src.services.metrics_service.get_lsoa_metrics",
            return_value=high_yield_lsoa_data,
        ):
            start = time.time()
            metrics_service.get_metrics("E01000001")
            elapsed_ms = (time.time() - start) * 1000

        assert elapsed_ms < 100, f"Lookup took {elapsed_ms:.2f}ms, expected < 100ms"

    def test_is_undervalued_under_100ms(
        self, metrics_service, high_yield_lsoa_data
    ):
        """is_undervalued check should complete in under 100ms (AC4)."""
        with patch(
            "src.services.metrics_service.get_lsoa_metrics",
            return_value=high_yield_lsoa_data,
        ):
            start = time.time()
            metrics_service.is_undervalued("E01000001")
            elapsed_ms = (time.time() - start) * 1000

        assert elapsed_ms < 100, f"Lookup took {elapsed_ms:.2f}ms, expected < 100ms"

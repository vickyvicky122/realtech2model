"""Tests for LSOA summary service."""

import time
from unittest.mock import MagicMock, patch

import pandas as pd
import pytest

from src.models.market import LsoaSummaryResponse
from src.services.lsoa_service import LsoaService
from src.services.exceptions import LsoaNotFoundError, ServiceUnavailableError


@pytest.fixture
def mock_duckdb_client():
    """Create a mock DuckDB client."""
    return MagicMock()


@pytest.fixture
def lsoa_service(mock_duckdb_client):
    """Create an LsoaService with mock client."""
    return LsoaService(mock_duckdb_client)


@pytest.fixture
def valid_lsoa_data():
    """Create mock data for a valid LSOA."""
    return pd.DataFrame({
        "lsoa_code": ["E01000001"],
        "predicted_price": [450000.0],
        "confidence_interval_lower": [405000.0],
        "confidence_interval_upper": [495000.0],
        "confidence": [0.82],
        "compartment": ["S"],
        "transition_prob": [0.35],
        "yield_pct": [5.8],
        "anomaly_score": [-12.3],
        "signal": ["STRONG_BUY"],
    })


@pytest.fixture
def infected_lsoa_data():
    """Create mock data for an Infected LSOA."""
    return pd.DataFrame({
        "lsoa_code": ["E01000002"],
        "predicted_price": [520000.0],
        "confidence_interval_lower": [468000.0],
        "confidence_interval_upper": [572000.0],
        "confidence": [0.75],
        "compartment": ["I"],
        "transition_prob": [0.0],
        "yield_pct": [4.2],
        "anomaly_score": [5.0],
        "signal": ["HOLD"],
    })


@pytest.fixture
def filtered_lsoa_data():
    """Create mock data for a FILTERED signal LSOA."""
    return pd.DataFrame({
        "lsoa_code": ["E01000003"],
        "predicted_price": [380000.0],
        "confidence_interval_lower": [300000.0],
        "confidence_interval_upper": [460000.0],
        "confidence": [0.35],
        "compartment": ["S"],
        "transition_prob": [0.25],
        "yield_pct": [6.0],
        "anomaly_score": [-8.0],
        "signal": ["FILTERED"],
    })


@pytest.fixture
def empty_data():
    """Create empty DataFrame for not found case."""
    return pd.DataFrame()


class TestGetSummary:
    """Tests for get_summary method."""

    def test_returns_lsoa_summary_response(self, lsoa_service, valid_lsoa_data):
        """Should return LsoaSummaryResponse with all fields."""
        with patch(
            "src.services.lsoa_service.get_lsoa_full_summary",
            return_value=valid_lsoa_data,
        ):
            result = lsoa_service.get_summary("E01000001")

        assert isinstance(result, LsoaSummaryResponse)

    def test_returns_correct_lsoa_code(self, lsoa_service, valid_lsoa_data):
        """Should return correct LSOA code."""
        with patch(
            "src.services.lsoa_service.get_lsoa_full_summary",
            return_value=valid_lsoa_data,
        ):
            result = lsoa_service.get_summary("E01000001")

        assert result.lsoa_code == "E01000001"

    def test_returns_predicted_price(self, lsoa_service, valid_lsoa_data):
        """Should return predicted price."""
        with patch(
            "src.services.lsoa_service.get_lsoa_full_summary",
            return_value=valid_lsoa_data,
        ):
            result = lsoa_service.get_summary("E01000001")

        assert result.predicted_price == 450000.0

    def test_returns_confidence_interval_as_tuple(
        self, lsoa_service, valid_lsoa_data
    ):
        """Should return confidence interval as tuple."""
        with patch(
            "src.services.lsoa_service.get_lsoa_full_summary",
            return_value=valid_lsoa_data,
        ):
            result = lsoa_service.get_summary("E01000001")

        assert result.confidence_interval == (405000.0, 495000.0)

    def test_returns_confidence_score(self, lsoa_service, valid_lsoa_data):
        """Should return confidence score."""
        with patch(
            "src.services.lsoa_service.get_lsoa_full_summary",
            return_value=valid_lsoa_data,
        ):
            result = lsoa_service.get_summary("E01000001")

        assert result.confidence == 0.82

    def test_returns_compartment(self, lsoa_service, valid_lsoa_data):
        """Should return SIR compartment."""
        with patch(
            "src.services.lsoa_service.get_lsoa_full_summary",
            return_value=valid_lsoa_data,
        ):
            result = lsoa_service.get_summary("E01000001")

        assert result.compartment == "S"

    def test_returns_transition_prob(self, lsoa_service, valid_lsoa_data):
        """Should return transition probability."""
        with patch(
            "src.services.lsoa_service.get_lsoa_full_summary",
            return_value=valid_lsoa_data,
        ):
            result = lsoa_service.get_summary("E01000001")

        assert result.transition_prob == 0.35

    def test_returns_yield_pct(self, lsoa_service, valid_lsoa_data):
        """Should return yield percentage."""
        with patch(
            "src.services.lsoa_service.get_lsoa_full_summary",
            return_value=valid_lsoa_data,
        ):
            result = lsoa_service.get_summary("E01000001")

        assert result.yield_pct == 5.8

    def test_returns_anomaly_score(self, lsoa_service, valid_lsoa_data):
        """Should return anomaly score."""
        with patch(
            "src.services.lsoa_service.get_lsoa_full_summary",
            return_value=valid_lsoa_data,
        ):
            result = lsoa_service.get_summary("E01000001")

        assert result.anomaly_score == -12.3

    def test_returns_signal(self, lsoa_service, valid_lsoa_data):
        """Should return investment signal."""
        with patch(
            "src.services.lsoa_service.get_lsoa_full_summary",
            return_value=valid_lsoa_data,
        ):
            result = lsoa_service.get_summary("E01000001")

        assert result.signal == "STRONG_BUY"

    def test_returns_signal_reason(self, lsoa_service, valid_lsoa_data):
        """Should return signal reason."""
        with patch(
            "src.services.lsoa_service.get_lsoa_full_summary",
            return_value=valid_lsoa_data,
        ):
            result = lsoa_service.get_summary("E01000001")

        assert result.signal_reason is not None
        assert len(result.signal_reason) > 0

    def test_strong_buy_reason_mentions_undervaluation(
        self, lsoa_service, valid_lsoa_data
    ):
        """STRONG_BUY signal reason should mention undervaluation."""
        with patch(
            "src.services.lsoa_service.get_lsoa_full_summary",
            return_value=valid_lsoa_data,
        ):
            result = lsoa_service.get_summary("E01000001")

        assert "Undervalued" in result.signal_reason

    def test_hold_signal_returns_hold_reason(
        self, lsoa_service, infected_lsoa_data
    ):
        """HOLD signal should have appropriate reason."""
        with patch(
            "src.services.lsoa_service.get_lsoa_full_summary",
            return_value=infected_lsoa_data,
        ):
            result = lsoa_service.get_summary("E01000002")

        assert result.signal == "HOLD"
        assert "growth" in result.signal_reason.lower() or "infected" in result.signal_reason.lower()

    def test_filtered_signal_mentions_confidence(
        self, lsoa_service, filtered_lsoa_data
    ):
        """FILTERED signal reason should mention confidence."""
        with patch(
            "src.services.lsoa_service.get_lsoa_full_summary",
            return_value=filtered_lsoa_data,
        ):
            result = lsoa_service.get_summary("E01000003")

        assert result.signal == "FILTERED"
        assert "confidence" in result.signal_reason.lower()


class TestErrorHandling:
    """Tests for error handling."""

    def test_raises_lsoa_not_found_for_invalid_code(
        self, lsoa_service, empty_data
    ):
        """Should raise LsoaNotFoundError for unknown LSOA code."""
        with patch(
            "src.services.lsoa_service.get_lsoa_full_summary",
            return_value=empty_data,
        ):
            with pytest.raises(LsoaNotFoundError) as exc_info:
                lsoa_service.get_summary("INVALID")

        assert exc_info.value.lsoa_code == "INVALID"

    def test_raises_service_unavailable_when_client_none(self):
        """Should raise ServiceUnavailableError when DuckDB client is None."""
        service = LsoaService(None)

        with pytest.raises(ServiceUnavailableError) as exc_info:
            service.get_summary("E01000001")

        assert exc_info.value.service_name == "LsoaService"


class TestDataValidation:
    """Tests for data validation."""

    def test_handles_invalid_compartment(self, lsoa_service):
        """Should default invalid compartment to R."""
        data = pd.DataFrame({
            "lsoa_code": ["E01000001"],
            "predicted_price": [450000.0],
            "confidence_interval_lower": [405000.0],
            "confidence_interval_upper": [495000.0],
            "confidence": [0.82],
            "compartment": ["X"],  # Invalid
            "transition_prob": [0.35],
            "yield_pct": [5.8],
            "anomaly_score": [-12.3],
            "signal": ["BUY"],
        })

        with patch(
            "src.services.lsoa_service.get_lsoa_full_summary",
            return_value=data,
        ):
            result = lsoa_service.get_summary("E01000001")

        assert result.compartment == "R"

    def test_handles_invalid_signal(self, lsoa_service):
        """Should default invalid signal to FILTERED."""
        data = pd.DataFrame({
            "lsoa_code": ["E01000001"],
            "predicted_price": [450000.0],
            "confidence_interval_lower": [405000.0],
            "confidence_interval_upper": [495000.0],
            "confidence": [0.82],
            "compartment": ["S"],
            "transition_prob": [0.35],
            "yield_pct": [5.8],
            "anomaly_score": [-12.3],
            "signal": ["INVALID_SIGNAL"],  # Invalid
        })

        with patch(
            "src.services.lsoa_service.get_lsoa_full_summary",
            return_value=data,
        ):
            result = lsoa_service.get_summary("E01000001")

        assert result.signal == "FILTERED"


class TestPerformance:
    """Tests for performance requirements."""

    def test_summary_lookup_under_500ms(self, lsoa_service, valid_lsoa_data):
        """Summary lookup should complete in under 500ms."""
        with patch(
            "src.services.lsoa_service.get_lsoa_full_summary",
            return_value=valid_lsoa_data,
        ):
            start = time.time()
            lsoa_service.get_summary("E01000001")
            elapsed_ms = (time.time() - start) * 1000

        assert elapsed_ms < 500, f"Lookup took {elapsed_ms:.2f}ms, expected < 500ms"

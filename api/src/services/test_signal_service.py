"""Tests for Investment Signal service."""

from unittest.mock import MagicMock, patch

import pandas as pd
import pytest

from src.models.market import SignalResponse
from src.services.signal_service import (
    SignalService,
    CONFIDENCE_THRESHOLD,
    STRONG_BUY_TRANSITION_PROB,
    STRONG_BUY_YIELD,
    STRONG_BUY_ANOMALY,
    OVERVALUATION_THRESHOLD,
)
from src.services.exceptions import LsoaNotFoundError, ServiceUnavailableError


@pytest.fixture
def mock_duckdb_client():
    """Create a mock DuckDB client."""
    return MagicMock()


@pytest.fixture
def signal_service(mock_duckdb_client):
    """Create a SignalService with mock client."""
    return SignalService(mock_duckdb_client)


@pytest.fixture
def strong_buy_data():
    """Create mock data for STRONG_BUY signal.

    Criteria: S compartment, transition_prob>0.3, yield>5%, anomaly<-10%
    """
    return pd.DataFrame({
        "lsoa_code": ["E01000001"],
        "compartment": ["S"],
        "transition_prob": [0.35],
        "yield_pct": [6.5],
        "anomaly_score": [-15.2],
        "confidence": [0.82],
    })


@pytest.fixture
def buy_data():
    """Create mock data for BUY signal.

    Criteria: S compartment, moderate metrics (not meeting STRONG_BUY)
    """
    return pd.DataFrame({
        "lsoa_code": ["E01000002"],
        "compartment": ["S"],
        "transition_prob": [0.25],  # Below STRONG_BUY threshold
        "yield_pct": [4.5],  # Below STRONG_BUY threshold
        "anomaly_score": [-5.0],  # Above STRONG_BUY threshold
        "confidence": [0.75],
    })


@pytest.fixture
def hold_data():
    """Create mock data for HOLD signal.

    Criteria: I compartment (mid-cycle)
    """
    return pd.DataFrame({
        "lsoa_code": ["E01000003"],
        "compartment": ["I"],
        "transition_prob": [0.0],
        "yield_pct": [4.0],
        "anomaly_score": [2.5],
        "confidence": [0.88],
    })


@pytest.fixture
def avoid_data():
    """Create mock data for AVOID signal.

    Criteria: R compartment, anomaly_score <= 10%
    """
    return pd.DataFrame({
        "lsoa_code": ["E01000004"],
        "compartment": ["R"],
        "transition_prob": [0.0],
        "yield_pct": [3.0],
        "anomaly_score": [5.0],  # Not overvalued enough for SELL
        "confidence": [0.90],
    })


@pytest.fixture
def sell_data():
    """Create mock data for SELL signal.

    Criteria: R compartment, anomaly_score > 10% (overvalued)
    """
    return pd.DataFrame({
        "lsoa_code": ["E01000005"],
        "compartment": ["R"],
        "transition_prob": [0.0],
        "yield_pct": [2.5],
        "anomaly_score": [15.0],  # Overvalued
        "confidence": [0.85],
    })


@pytest.fixture
def filtered_data():
    """Create mock data for FILTERED signal.

    Criteria: confidence < 0.5
    """
    return pd.DataFrame({
        "lsoa_code": ["E01000006"],
        "compartment": ["S"],
        "transition_prob": [0.40],
        "yield_pct": [7.0],
        "anomaly_score": [-20.0],
        "confidence": [0.35],  # Low confidence
    })


@pytest.fixture
def empty_data():
    """Create empty DataFrame for not found case."""
    return pd.DataFrame()


class TestStrongBuySignal:
    """Tests for STRONG_BUY signal generation (AC1)."""

    def test_returns_strong_buy_when_all_criteria_met(
        self, signal_service, strong_buy_data
    ):
        """Should return STRONG_BUY when all criteria are met."""
        with patch(
            "src.services.signal_service.get_lsoa_signal_data",
            return_value=strong_buy_data,
        ):
            result = signal_service.get_signal("E01000001")

        assert result.signal == "STRONG_BUY"

    def test_strong_buy_reason_includes_undervaluation(
        self, signal_service, strong_buy_data
    ):
        """STRONG_BUY reason should mention undervaluation."""
        with patch(
            "src.services.signal_service.get_lsoa_signal_data",
            return_value=strong_buy_data,
        ):
            result = signal_service.get_signal("E01000001")

        assert "Undervalued" in result.signal_reason
        assert "15.2%" in result.signal_reason

    def test_strong_buy_reason_includes_transition_probability(
        self, signal_service, strong_buy_data
    ):
        """STRONG_BUY reason should mention transition probability."""
        with patch(
            "src.services.signal_service.get_lsoa_signal_data",
            return_value=strong_buy_data,
        ):
            result = signal_service.get_signal("E01000001")

        assert "Susceptible" in result.signal_reason
        assert "transition probability" in result.signal_reason


class TestBuySignal:
    """Tests for BUY signal generation (AC2)."""

    def test_returns_buy_for_susceptible_with_moderate_metrics(
        self, signal_service, buy_data
    ):
        """Should return BUY for Susceptible with moderate metrics."""
        with patch(
            "src.services.signal_service.get_lsoa_signal_data",
            return_value=buy_data,
        ):
            result = signal_service.get_signal("E01000002")

        assert result.signal == "BUY"

    def test_buy_reason_mentions_susceptible(self, signal_service, buy_data):
        """BUY reason should mention Susceptible area."""
        with patch(
            "src.services.signal_service.get_lsoa_signal_data",
            return_value=buy_data,
        ):
            result = signal_service.get_signal("E01000002")

        assert "Susceptible" in result.signal_reason

    def test_returns_buy_not_strong_buy_when_yield_below_threshold(
        self, signal_service
    ):
        """Should return BUY (not STRONG_BUY) when yield is below threshold."""
        data = pd.DataFrame({
            "lsoa_code": ["E01000007"],
            "compartment": ["S"],
            "transition_prob": [0.40],  # Above threshold
            "yield_pct": [4.5],  # Below 5% threshold
            "anomaly_score": [-15.0],  # Below -10% threshold
            "confidence": [0.80],
        })

        with patch(
            "src.services.signal_service.get_lsoa_signal_data",
            return_value=data,
        ):
            result = signal_service.get_signal("E01000007")

        assert result.signal == "BUY"


class TestHoldSignal:
    """Tests for HOLD signal generation (AC3)."""

    def test_returns_hold_for_infected_compartment(
        self, signal_service, hold_data
    ):
        """Should return HOLD for Infected compartment."""
        with patch(
            "src.services.signal_service.get_lsoa_signal_data",
            return_value=hold_data,
        ):
            result = signal_service.get_signal("E01000003")

        assert result.signal == "HOLD"

    def test_hold_reason_mentions_active_growth(self, signal_service, hold_data):
        """HOLD reason should mention active growth phase."""
        with patch(
            "src.services.signal_service.get_lsoa_signal_data",
            return_value=hold_data,
        ):
            result = signal_service.get_signal("E01000003")

        assert "Active growth" in result.signal_reason or "Infected" in result.signal_reason


class TestAvoidSignal:
    """Tests for AVOID signal generation (AC4)."""

    def test_returns_avoid_for_recovered_compartment(
        self, signal_service, avoid_data
    ):
        """Should return AVOID for Recovered compartment (not overvalued)."""
        with patch(
            "src.services.signal_service.get_lsoa_signal_data",
            return_value=avoid_data,
        ):
            result = signal_service.get_signal("E01000004")

        assert result.signal == "AVOID"

    def test_avoid_reason_mentions_peaked_market(self, signal_service, avoid_data):
        """AVOID reason should mention peaked market."""
        with patch(
            "src.services.signal_service.get_lsoa_signal_data",
            return_value=avoid_data,
        ):
            result = signal_service.get_signal("E01000004")

        assert "Peaked" in result.signal_reason or "Recovered" in result.signal_reason


class TestSellSignal:
    """Tests for SELL signal generation (AC4)."""

    def test_returns_sell_for_overvalued_recovered(
        self, signal_service, sell_data
    ):
        """Should return SELL for Recovered compartment when overvalued > 10%."""
        with patch(
            "src.services.signal_service.get_lsoa_signal_data",
            return_value=sell_data,
        ):
            result = signal_service.get_signal("E01000005")

        assert result.signal == "SELL"

    def test_sell_reason_mentions_overvaluation(self, signal_service, sell_data):
        """SELL reason should mention overvaluation."""
        with patch(
            "src.services.signal_service.get_lsoa_signal_data",
            return_value=sell_data,
        ):
            result = signal_service.get_signal("E01000005")

        assert "overvalued" in result.signal_reason.lower()


class TestFilteredSignal:
    """Tests for FILTERED signal generation (AC5)."""

    def test_returns_filtered_for_low_confidence(
        self, signal_service, filtered_data
    ):
        """Should return FILTERED when confidence < 0.5."""
        with patch(
            "src.services.signal_service.get_lsoa_signal_data",
            return_value=filtered_data,
        ):
            result = signal_service.get_signal("E01000006")

        assert result.signal == "FILTERED"

    def test_filtered_reason_mentions_low_confidence(
        self, signal_service, filtered_data
    ):
        """FILTERED reason should mention low confidence."""
        with patch(
            "src.services.signal_service.get_lsoa_signal_data",
            return_value=filtered_data,
        ):
            result = signal_service.get_signal("E01000006")

        assert "confidence" in result.signal_reason.lower()

    def test_filtered_takes_priority_over_strong_buy_criteria(
        self, signal_service, filtered_data
    ):
        """FILTERED should be returned even if other criteria meet STRONG_BUY."""
        # filtered_data has STRONG_BUY metrics but low confidence
        with patch(
            "src.services.signal_service.get_lsoa_signal_data",
            return_value=filtered_data,
        ):
            result = signal_service.get_signal("E01000006")

        assert result.signal == "FILTERED"


class TestSignalResponse:
    """Tests for signal response structure (AC6)."""

    def test_response_includes_signal_and_reason(
        self, signal_service, strong_buy_data
    ):
        """Response should include both signal and signal_reason."""
        with patch(
            "src.services.signal_service.get_lsoa_signal_data",
            return_value=strong_buy_data,
        ):
            result = signal_service.get_signal("E01000001")

        assert isinstance(result, SignalResponse)
        assert hasattr(result, "signal")
        assert hasattr(result, "signal_reason")
        assert result.signal is not None
        assert result.signal_reason is not None
        assert len(result.signal_reason) > 0

    def test_response_includes_lsoa_code(self, signal_service, strong_buy_data):
        """Response should include the LSOA code."""
        with patch(
            "src.services.signal_service.get_lsoa_signal_data",
            return_value=strong_buy_data,
        ):
            result = signal_service.get_signal("E01000001")

        assert result.lsoa_code == "E01000001"


class TestErrorHandling:
    """Tests for error handling."""

    def test_raises_lsoa_not_found_for_invalid_code(
        self, signal_service, empty_data
    ):
        """Should raise LsoaNotFoundError for unknown LSOA code."""
        with patch(
            "src.services.signal_service.get_lsoa_signal_data",
            return_value=empty_data,
        ):
            with pytest.raises(LsoaNotFoundError) as exc_info:
                signal_service.get_signal("INVALID")

        assert exc_info.value.lsoa_code == "INVALID"

    def test_raises_service_unavailable_when_client_none(self):
        """Should raise ServiceUnavailableError when DuckDB client is None."""
        service = SignalService(None)

        with pytest.raises(ServiceUnavailableError) as exc_info:
            service.get_signal("E01000001")

        assert exc_info.value.service_name == "SignalService"


class TestThresholdConstants:
    """Tests for threshold constants."""

    def test_confidence_threshold_is_0_5(self):
        """Confidence threshold should be 0.5."""
        assert CONFIDENCE_THRESHOLD == 0.5

    def test_strong_buy_transition_prob_is_0_3(self):
        """STRONG_BUY transition probability threshold should be 0.3."""
        assert STRONG_BUY_TRANSITION_PROB == 0.3

    def test_strong_buy_yield_is_5(self):
        """STRONG_BUY yield threshold should be 5.0%."""
        assert STRONG_BUY_YIELD == 5.0

    def test_strong_buy_anomaly_is_negative_10(self):
        """STRONG_BUY anomaly threshold should be -10.0%."""
        assert STRONG_BUY_ANOMALY == -10.0

    def test_overvaluation_threshold_is_10(self):
        """Overvaluation threshold should be 10.0%."""
        assert OVERVALUATION_THRESHOLD == 10.0


class TestEdgeCases:
    """Tests for edge cases and boundary conditions."""

    def test_confidence_exactly_at_threshold(self, signal_service):
        """Confidence exactly at 0.5 should NOT be filtered."""
        data = pd.DataFrame({
            "lsoa_code": ["E01000008"],
            "compartment": ["S"],
            "transition_prob": [0.25],
            "yield_pct": [4.0],
            "anomaly_score": [-5.0],
            "confidence": [0.5],  # Exactly at threshold
        })

        with patch(
            "src.services.signal_service.get_lsoa_signal_data",
            return_value=data,
        ):
            result = signal_service.get_signal("E01000008")

        # 0.5 is not less than 0.5, so should NOT be filtered
        assert result.signal != "FILTERED"

    def test_anomaly_exactly_at_overvaluation_threshold(self, signal_service):
        """Anomaly exactly at 10% should return AVOID (not SELL)."""
        data = pd.DataFrame({
            "lsoa_code": ["E01000009"],
            "compartment": ["R"],
            "transition_prob": [0.0],
            "yield_pct": [3.0],
            "anomaly_score": [10.0],  # Exactly at threshold
            "confidence": [0.80],
        })

        with patch(
            "src.services.signal_service.get_lsoa_signal_data",
            return_value=data,
        ):
            result = signal_service.get_signal("E01000009")

        # 10.0 is not greater than 10.0, so should be AVOID
        assert result.signal == "AVOID"

    def test_unknown_compartment_defaults_to_avoid(self, signal_service):
        """Unknown compartment should default to AVOID."""
        data = pd.DataFrame({
            "lsoa_code": ["E01000010"],
            "compartment": ["X"],  # Invalid compartment
            "transition_prob": [0.0],
            "yield_pct": [5.0],
            "anomaly_score": [0.0],
            "confidence": [0.80],
        })

        with patch(
            "src.services.signal_service.get_lsoa_signal_data",
            return_value=data,
        ):
            result = signal_service.get_signal("E01000010")

        assert result.signal == "AVOID"

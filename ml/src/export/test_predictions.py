"""Tests for prediction export module."""

import pytest

from src.export.predictions import (
    compute_investment_signal,
    InvestmentSignal,
    SIGNALS,
)


class TestComputeInvestmentSignal:
    """Tests for compute_investment_signal function."""

    def test_low_confidence_filtered(self):
        """Low confidence should return FILTERED."""
        result = compute_investment_signal(
            compartment="S",
            transition_prob=0.5,
            anomaly_score=-20,
            confidence=0.3,
        )

        assert result.signal == "FILTERED"
        assert "confidence" in result.reason.lower()

    def test_susceptible_strong_buy(self):
        """Susceptible + high transition + undervalued = STRONG_BUY."""
        result = compute_investment_signal(
            compartment="S",
            transition_prob=0.4,
            anomaly_score=-15,
            confidence=0.8,
        )

        assert result.signal == "STRONG_BUY"

    def test_susceptible_buy(self):
        """Susceptible with moderate metrics = BUY."""
        result = compute_investment_signal(
            compartment="S",
            transition_prob=0.25,
            anomaly_score=-3,
            confidence=0.8,
        )

        assert result.signal == "BUY"

    def test_susceptible_hold(self):
        """Stable susceptible = HOLD."""
        result = compute_investment_signal(
            compartment="S",
            transition_prob=0.1,
            anomaly_score=2,
            confidence=0.8,
        )

        assert result.signal == "HOLD"

    def test_infected_hold(self):
        """Infected compartment = HOLD."""
        result = compute_investment_signal(
            compartment="I",
            transition_prob=0.0,
            anomaly_score=5,
            confidence=0.8,
        )

        assert result.signal == "HOLD"

    def test_recovered_sell(self):
        """Recovered + overvalued = SELL."""
        result = compute_investment_signal(
            compartment="R",
            transition_prob=0.0,
            anomaly_score=15,
            confidence=0.8,
        )

        assert result.signal == "SELL"

    def test_recovered_avoid(self):
        """Recovered without overvaluation = AVOID."""
        result = compute_investment_signal(
            compartment="R",
            transition_prob=0.0,
            anomaly_score=5,
            confidence=0.8,
        )

        assert result.signal == "AVOID"

    def test_all_signals_valid(self):
        """All returned signals should be in SIGNALS list."""
        test_cases = [
            ("S", 0.5, -20, 0.3),  # FILTERED
            ("S", 0.5, -20, 0.8),  # STRONG_BUY
            ("S", 0.25, -3, 0.8),  # BUY
            ("S", 0.1, 2, 0.8),    # HOLD
            ("I", 0.0, 5, 0.8),    # HOLD
            ("R", 0.0, 15, 0.8),   # SELL
            ("R", 0.0, 5, 0.8),    # AVOID
        ]

        for compartment, trans, anom, conf in test_cases:
            result = compute_investment_signal(
                compartment=compartment,
                transition_prob=trans,
                anomaly_score=anom,
                confidence=conf,
            )
            assert result.signal in SIGNALS

    def test_reason_not_empty(self):
        """All signals should have a reason."""
        result = compute_investment_signal(
            compartment="S",
            transition_prob=0.5,
            anomaly_score=-20,
            confidence=0.8,
        )

        assert result.reason
        assert len(result.reason) > 5


class TestInvestmentSignal:
    """Tests for InvestmentSignal dataclass."""

    def test_create_signal(self):
        """Should create signal with fields."""
        signal = InvestmentSignal(signal="BUY", reason="Test reason")

        assert signal.signal == "BUY"
        assert signal.reason == "Test reason"

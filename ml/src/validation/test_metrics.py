"""Tests for validation metrics module."""

import numpy as np
import pytest

from src.validation.metrics import (
    calculate_mae,
    calculate_rmse,
    calculate_r2,
    calculate_mape,
    calculate_all_metrics,
    calculate_improvement,
    check_baseline_improvement,
    MetricsResult,
    THRESHOLDS,
)


class TestCalculateMAE:
    """Tests for calculate_mae function."""

    def test_perfect_predictions(self):
        """MAE should be 0 for perfect predictions."""
        y_true = np.array([100, 200, 300])
        y_pred = np.array([100, 200, 300])

        result = calculate_mae(y_true, y_pred)

        assert result == 0.0

    def test_constant_error(self):
        """MAE should equal constant error."""
        y_true = np.array([100, 200, 300])
        y_pred = np.array([110, 210, 310])  # All off by 10

        result = calculate_mae(y_true, y_pred)

        assert result == 10.0

    def test_positive_and_negative_errors(self):
        """MAE should be mean of absolute errors."""
        y_true = np.array([100, 200])
        y_pred = np.array([110, 190])  # +10 and -10

        result = calculate_mae(y_true, y_pred)

        assert result == 10.0


class TestCalculateRMSE:
    """Tests for calculate_rmse function."""

    def test_perfect_predictions(self):
        """RMSE should be 0 for perfect predictions."""
        y_true = np.array([100, 200, 300])
        y_pred = np.array([100, 200, 300])

        result = calculate_rmse(y_true, y_pred)

        assert result == 0.0

    def test_constant_error(self):
        """RMSE should equal constant error."""
        y_true = np.array([100, 200, 300])
        y_pred = np.array([110, 210, 310])  # All off by 10

        result = calculate_rmse(y_true, y_pred)

        assert result == 10.0

    def test_rmse_greater_than_mae(self):
        """RMSE should be >= MAE due to squaring."""
        y_true = np.array([100, 200])
        y_pred = np.array([100, 220])  # 0 and 20

        mae = calculate_mae(y_true, y_pred)
        rmse = calculate_rmse(y_true, y_pred)

        assert rmse >= mae


class TestCalculateR2:
    """Tests for calculate_r2 function."""

    def test_perfect_predictions(self):
        """R2 should be 1.0 for perfect predictions."""
        y_true = np.array([100, 200, 300])
        y_pred = np.array([100, 200, 300])

        result = calculate_r2(y_true, y_pred)

        assert result == 1.0

    def test_mean_baseline(self):
        """R2 should be 0 when predicting mean."""
        y_true = np.array([100, 200, 300])
        y_pred = np.array([200, 200, 200])  # Predict mean

        result = calculate_r2(y_true, y_pred)

        assert np.isclose(result, 0.0)

    def test_negative_r2(self):
        """R2 can be negative for bad predictions."""
        y_true = np.array([100, 200, 300])
        y_pred = np.array([300, 200, 100])  # Inverted

        result = calculate_r2(y_true, y_pred)

        assert result < 0


class TestCalculateMAPE:
    """Tests for calculate_mape function."""

    def test_perfect_predictions(self):
        """MAPE should be 0 for perfect predictions."""
        y_true = np.array([100, 200, 300])
        y_pred = np.array([100, 200, 300])

        result = calculate_mape(y_true, y_pred)

        assert result == 0.0

    def test_percentage_error(self):
        """MAPE should be mean percentage error."""
        y_true = np.array([100, 200])
        y_pred = np.array([110, 220])  # 10% off

        result = calculate_mape(y_true, y_pred)

        assert np.isclose(result, 10.0)


class TestMetricsResult:
    """Tests for MetricsResult dataclass."""

    def test_passes_mae_threshold_under(self):
        """Should pass when MAE under threshold."""
        result = MetricsResult(mae=40000, rmse=50000, r2=0.8, mape=10, n_samples=100)

        assert result.passes_mae_threshold()

    def test_passes_mae_threshold_over(self):
        """Should fail when MAE over threshold."""
        result = MetricsResult(mae=60000, rmse=70000, r2=0.7, mape=15, n_samples=100)

        assert not result.passes_mae_threshold()

    def test_to_dict(self):
        """Should convert to dictionary."""
        result = MetricsResult(mae=40000, rmse=50000, r2=0.8, mape=10, n_samples=100)

        d = result.to_dict()

        assert d["mae"] == 40000
        assert d["r2"] == 0.8


class TestCalculateImprovement:
    """Tests for calculate_improvement function."""

    def test_positive_improvement(self):
        """Lower MAE means positive improvement."""
        model_mae = 40000
        baseline_mae = 50000

        result = calculate_improvement(model_mae, baseline_mae)

        assert result == 0.20  # 20% improvement

    def test_no_improvement(self):
        """Same MAE means no improvement."""
        model_mae = 50000
        baseline_mae = 50000

        result = calculate_improvement(model_mae, baseline_mae)

        assert result == 0.0

    def test_negative_improvement(self):
        """Higher MAE means negative improvement."""
        model_mae = 60000
        baseline_mae = 50000

        result = calculate_improvement(model_mae, baseline_mae)

        assert result == -0.20  # 20% worse


class TestCheckBaselineImprovement:
    """Tests for check_baseline_improvement function."""

    def test_passes_all_baselines(self):
        """Should pass when all baselines beat by >10%."""
        model_mae = 40000
        baseline_maes = {"mean": 50000, "hedonic": 55000}

        passed, improvements = check_baseline_improvement(model_mae, baseline_maes)

        assert passed
        assert improvements["mean"] == 0.20
        assert improvements["hedonic"] > 0.10

    def test_fails_one_baseline(self):
        """Should fail when one baseline not beat by 10%."""
        model_mae = 45000
        baseline_maes = {"mean": 50000, "hedonic": 48000}  # Only 6% better than hedonic

        passed, improvements = check_baseline_improvement(model_mae, baseline_maes)

        assert not passed

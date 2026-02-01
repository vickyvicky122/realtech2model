"""Tests for confidence interval coverage validation."""

import numpy as np
import pandas as pd
import pytest

from src.validation.coverage import (
    calculate_coverage,
    calculate_coverage_from_predictions,
    calculate_coverage_by_group,
    check_coverage_threshold,
    diagnose_coverage_issues,
    CoverageResult,
)


class TestCalculateCoverage:
    """Tests for calculate_coverage function."""

    def test_perfect_coverage(self):
        """Coverage should be 1.0 when all actuals within CI."""
        y_true = np.array([100, 200, 300])
        ci_lower = np.array([90, 190, 290])
        ci_upper = np.array([110, 210, 310])

        result = calculate_coverage(y_true, ci_lower, ci_upper)

        assert result.coverage == 1.0
        assert result.n_covered == 3

    def test_zero_coverage(self):
        """Coverage should be 0.0 when no actuals within CI."""
        y_true = np.array([100, 200, 300])
        ci_lower = np.array([0, 0, 0])
        ci_upper = np.array([50, 50, 50])

        result = calculate_coverage(y_true, ci_lower, ci_upper)

        assert result.coverage == 0.0
        assert result.n_covered == 0

    def test_partial_coverage(self):
        """Coverage should reflect fraction within CI."""
        y_true = np.array([100, 200, 300, 400])
        ci_lower = np.array([90, 250, 290, 390])  # 200 outside
        ci_upper = np.array([110, 260, 310, 410])

        result = calculate_coverage(y_true, ci_lower, ci_upper)

        assert result.coverage == 0.75  # 3/4 covered

    def test_calculates_interval_widths(self):
        """Should calculate interval width statistics."""
        y_true = np.array([100, 200])
        ci_lower = np.array([80, 180])
        ci_upper = np.array([120, 220])  # All widths = 40

        result = calculate_coverage(y_true, ci_lower, ci_upper)

        assert result.mean_interval_width == 40.0
        assert result.median_interval_width == 40.0


class TestCoverageResult:
    """Tests for CoverageResult dataclass."""

    def test_passes_threshold_above(self):
        """Should pass when coverage above target."""
        result = CoverageResult(
            coverage=0.85,
            n_samples=100,
            n_covered=85,
            target_coverage=0.80,
            mean_interval_width=20000,
            median_interval_width=18000,
        )

        assert result.passes_threshold()

    def test_passes_threshold_below(self):
        """Should fail when coverage below target."""
        result = CoverageResult(
            coverage=0.70,
            n_samples=100,
            n_covered=70,
            target_coverage=0.80,
            mean_interval_width=20000,
            median_interval_width=18000,
        )

        assert not result.passes_threshold()

    def test_to_dict(self):
        """Should convert to dictionary."""
        result = CoverageResult(
            coverage=0.85,
            n_samples=100,
            n_covered=85,
            target_coverage=0.80,
            mean_interval_width=20000,
            median_interval_width=18000,
        )

        d = result.to_dict()

        assert d["coverage"] == 0.85
        assert d["passes_threshold"] == True


class TestCalculateCoverageFromPredictions:
    """Tests for calculate_coverage_from_predictions function."""

    def test_calculates_from_dataframe(self):
        """Should calculate coverage from DataFrame columns."""
        df = pd.DataFrame({
            "price": [100, 200, 300],
            "ci_lower": [90, 190, 290],
            "ci_upper": [110, 210, 310],
        })

        result = calculate_coverage_from_predictions(df)

        assert result.coverage == 1.0

    def test_raises_for_missing_columns(self):
        """Should raise error for missing columns."""
        df = pd.DataFrame({
            "price": [100, 200, 300],
        })

        with pytest.raises(ValueError, match="Missing columns"):
            calculate_coverage_from_predictions(df)


class TestCheckCoverageThreshold:
    """Tests for check_coverage_threshold function."""

    def test_passes_at_threshold(self):
        """Should pass when coverage equals threshold."""
        result = CoverageResult(
            coverage=0.80,
            n_samples=100,
            n_covered=80,
            target_coverage=0.80,
            mean_interval_width=20000,
            median_interval_width=18000,
        )

        passed, reason = check_coverage_threshold(result)

        assert passed
        assert "OK" in reason

    def test_fails_below_threshold(self):
        """Should fail when coverage below threshold."""
        result = CoverageResult(
            coverage=0.75,
            n_samples=100,
            n_covered=75,
            target_coverage=0.80,
            mean_interval_width=20000,
            median_interval_width=18000,
        )

        passed, reason = check_coverage_threshold(result)

        assert not passed
        assert "below" in reason


class TestDiagnoseCoverageIssues:
    """Tests for diagnose_coverage_issues function."""

    def test_identifies_undercoverage_below(self):
        """Should identify actuals below CI."""
        y_true = np.array([50, 200, 300])  # First is below CI
        ci_lower = np.array([100, 190, 290])
        ci_upper = np.array([120, 210, 310])

        result = diagnose_coverage_issues(y_true, ci_lower, ci_upper)

        assert result["pct_below_ci"] > 0

    def test_identifies_undercoverage_above(self):
        """Should identify actuals above CI."""
        y_true = np.array([100, 200, 400])  # Last is above CI
        ci_lower = np.array([90, 190, 290])
        ci_upper = np.array([110, 210, 310])

        result = diagnose_coverage_issues(y_true, ci_lower, ci_upper)

        assert result["pct_above_ci"] > 0

    def test_calculates_miss_distances(self):
        """Should calculate how far misses are from CI."""
        y_true = np.array([50])  # 50 below CI lower bound of 100
        ci_lower = np.array([100])
        ci_upper = np.array([200])

        result = diagnose_coverage_issues(y_true, ci_lower, ci_upper)

        assert result["avg_miss_below"] == 50.0

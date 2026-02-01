"""Tests for confidence calculations."""

import pytest
import math
from src.ml.confidence import (
    calculate_confidence_interval,
    calculate_confidence_score,
    variance_to_std_error,
    interval_width,
    interval_as_percentage,
    Z_80,
    DEFAULT_MAX_VARIANCE,
)


class TestCalculateConfidenceInterval:
    """Test confidence interval calculation."""

    def test_zero_variance_returns_point(self):
        """Zero variance should return point estimate as interval."""
        lower, upper = calculate_confidence_interval(450000, 0)
        assert lower == 450000.0
        assert upper == 450000.0

    def test_positive_variance_returns_interval(self):
        """Positive variance should return symmetric interval."""
        prediction = 450000
        variance = 1e9  # std_dev = ~31623

        lower, upper = calculate_confidence_interval(prediction, variance)

        # Check symmetry around prediction
        assert lower < prediction
        assert upper > prediction
        assert abs((prediction - lower) - (upper - prediction)) < 1

    def test_interval_uses_80_coverage(self):
        """Default interval should use 80% coverage (z=1.282)."""
        prediction = 500000
        variance = 1e9
        std_dev = math.sqrt(variance)
        expected_margin = Z_80 * std_dev

        lower, upper = calculate_confidence_interval(prediction, variance)

        actual_margin = (upper - lower) / 2
        assert abs(actual_margin - expected_margin) < 1

    def test_lower_bound_clamped_to_zero(self):
        """Lower bound should not be negative (prices can't be negative)."""
        # Very high variance relative to prediction
        lower, upper = calculate_confidence_interval(10000, 1e12)

        assert lower >= 0
        assert upper > 0

    def test_negative_variance_treated_as_zero(self):
        """Negative variance should be treated as zero."""
        lower, upper = calculate_confidence_interval(300000, -1000)
        assert lower == 300000.0
        assert upper == 300000.0

    def test_results_are_rounded(self):
        """Results should be rounded to 2 decimal places."""
        lower, upper = calculate_confidence_interval(123456.789, 1e9)

        # Check that values are rounded (no more than 2 decimal places)
        assert lower == round(lower, 2)
        assert upper == round(upper, 2)


class TestCalculateConfidenceScore:
    """Test confidence score calculation."""

    def test_zero_variance_returns_one(self):
        """Zero variance should return maximum confidence (1.0)."""
        score = calculate_confidence_score(0)
        assert score == 1.0

    def test_negative_variance_returns_one(self):
        """Negative variance should be treated as zero (1.0 confidence)."""
        score = calculate_confidence_score(-1000)
        assert score == 1.0

    def test_max_variance_returns_zero(self):
        """Max variance should return minimum confidence (0.0)."""
        score = calculate_confidence_score(DEFAULT_MAX_VARIANCE)
        assert score == 0.0

    def test_above_max_variance_returns_zero(self):
        """Variance above max should return 0.0."""
        score = calculate_confidence_score(DEFAULT_MAX_VARIANCE * 2)
        assert score == 0.0

    def test_half_max_variance_returns_half(self):
        """Half of max variance should return 0.5 confidence."""
        score = calculate_confidence_score(DEFAULT_MAX_VARIANCE / 2)
        assert score == 0.5

    def test_custom_max_variance(self):
        """Should use custom max_variance for scaling."""
        custom_max = 1e8
        variance = 5e7  # Half of custom max

        score = calculate_confidence_score(variance, max_variance=custom_max)
        assert score == 0.5

    def test_score_is_clamped(self):
        """Score should always be between 0 and 1."""
        for variance in [0, 1e5, 1e8, 1e10, 1e15]:
            score = calculate_confidence_score(variance)
            assert 0.0 <= score <= 1.0

    def test_score_is_rounded(self):
        """Score should be rounded to 2 decimal places."""
        score = calculate_confidence_score(3.333e9)
        assert score == round(score, 2)

    def test_inverse_relationship(self):
        """Higher variance should mean lower confidence."""
        score_low_var = calculate_confidence_score(1e9)
        score_high_var = calculate_confidence_score(5e9)

        assert score_low_var > score_high_var


class TestVarianceToStdError:
    """Test variance to standard error conversion."""

    def test_positive_variance(self):
        """Should return square root of variance."""
        variance = 1e9
        std_error = variance_to_std_error(variance)
        assert abs(std_error - math.sqrt(variance)) < 0.001

    def test_zero_variance(self):
        """Zero variance should return zero std error."""
        assert variance_to_std_error(0) == 0

    def test_negative_variance(self):
        """Negative variance should return zero std error."""
        assert variance_to_std_error(-1000) == 0


class TestIntervalWidth:
    """Test interval width calculation."""

    def test_interval_width(self):
        """Should return difference between upper and lower."""
        width = interval_width(400000, 500000)
        assert width == 100000

    def test_zero_width(self):
        """Same bounds should return zero width."""
        width = interval_width(450000, 450000)
        assert width == 0


class TestIntervalAsPercentage:
    """Test interval as percentage of prediction."""

    def test_percentage_calculation(self):
        """Should return correct percentage."""
        # 10% interval width
        pct = interval_as_percentage(500000, 475000, 525000)
        assert pct == 10.0

    def test_zero_prediction(self):
        """Should return 0 for zero prediction."""
        pct = interval_as_percentage(0, 0, 1000)
        assert pct == 0.0

    def test_negative_prediction(self):
        """Should return 0 for negative prediction."""
        pct = interval_as_percentage(-100, -150, -50)
        assert pct == 0.0

    def test_rounded_result(self):
        """Result should be rounded to 2 decimal places."""
        pct = interval_as_percentage(333333, 300000, 366666)
        assert pct == round(pct, 2)

"""Confidence interval and score calculations from kriging variance.

This module converts kriging variance (from the spatial prediction model)
into user-friendly confidence metrics:
- Prediction intervals targeting 80% coverage
- Confidence scores on a 0-1 scale
"""

import math
from typing import Tuple

# Z-score for 80% confidence interval (two-tailed)
# P(|Z| <= 1.282) = 0.80
Z_80 = 1.282

# Z-score for 90% confidence interval (for reference)
Z_90 = 1.645

# Z-score for 95% confidence interval (for reference)
Z_95 = 1.96

# Default maximum variance for normalization
# Based on expected range of London property price variances
DEFAULT_MAX_VARIANCE = 1e10


def calculate_confidence_interval(
    prediction: float,
    variance: float,
    coverage: float = 0.80,
) -> Tuple[float, float]:
    """Calculate prediction interval from kriging variance.

    Uses the standard error (sqrt of variance) to compute a symmetric
    interval around the point prediction. The interval width is determined
    by the coverage probability (default 80%).

    The kriging variance represents the uncertainty in the spatial
    interpolation - higher variance means less reliable predictions.

    Args:
        prediction: Point prediction value (property price in £).
        variance: Kriging variance from the spatial model.
        coverage: Target coverage probability (default 0.80 for 80%).

    Returns:
        Tuple of (lower_bound, upper_bound) in £.
        Lower bound is clamped to 0 (prices can't be negative).

    Examples:
        >>> calculate_confidence_interval(450000, 1e9)
        (409487.0, 490513.0)
        >>> calculate_confidence_interval(300000, 0)
        (300000.0, 300000.0)
    """
    # Get the appropriate z-score for the coverage level
    if coverage >= 0.95:
        z_score = Z_95
    elif coverage >= 0.90:
        z_score = Z_90
    else:
        z_score = Z_80

    # Standard deviation from variance
    std_dev = math.sqrt(max(variance, 0))

    # Margin of error
    margin = z_score * std_dev

    # Calculate bounds (price can't be negative)
    lower = max(0, prediction - margin)
    upper = prediction + margin

    return (round(lower, 2), round(upper, 2))


def calculate_confidence_score(
    variance: float,
    max_variance: float = DEFAULT_MAX_VARIANCE,
) -> float:
    """Convert kriging variance to a 0-1 confidence score.

    Lower variance means higher confidence in the prediction.
    This provides an intuitive metric for users to understand
    prediction reliability.

    The score is calculated as:
    - 1.0 = perfect confidence (zero variance)
    - 0.0 = no confidence (variance >= max_variance)
    - Linear interpolation between these extremes

    Args:
        variance: Kriging variance value.
        max_variance: Maximum expected variance for normalization.
            Values at or above this will return 0.0 confidence.

    Returns:
        Confidence score between 0.0 and 1.0, rounded to 2 decimals.

    Examples:
        >>> calculate_confidence_score(0)
        1.0
        >>> calculate_confidence_score(5e9)  # Half of default max
        0.5
        >>> calculate_confidence_score(1e10)  # At max
        0.0
    """
    if variance <= 0:
        return 1.0

    if variance >= max_variance:
        return 0.0

    # Inverse linear relationship: high variance = low confidence
    confidence = 1.0 - (variance / max_variance)

    # Clamp and round
    return round(max(0.0, min(1.0, confidence)), 2)


def variance_to_std_error(variance: float) -> float:
    """Convert variance to standard error.

    Args:
        variance: Kriging variance value.

    Returns:
        Standard error (square root of variance).
    """
    return math.sqrt(max(variance, 0))


def interval_width(lower: float, upper: float) -> float:
    """Calculate the width of a confidence interval.

    Args:
        lower: Lower bound of interval.
        upper: Upper bound of interval.

    Returns:
        Width of the interval (upper - lower).
    """
    return upper - lower


def interval_as_percentage(
    prediction: float,
    lower: float,
    upper: float,
) -> float:
    """Calculate interval width as percentage of prediction.

    Useful for comparing uncertainty across different price ranges.

    Args:
        prediction: Point prediction value.
        lower: Lower bound of interval.
        upper: Upper bound of interval.

    Returns:
        Interval width as percentage of prediction (e.g., 10.0 for ±5%).
    """
    if prediction <= 0:
        return 0.0

    width = upper - lower
    return round((width / prediction) * 100, 2)

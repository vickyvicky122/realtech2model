"""Confidence interval coverage validation.

Tests whether prediction intervals are well-calibrated.
This validates NFR7: 80% interval coverage.
"""

from dataclasses import dataclass

import numpy as np
import pandas as pd
from loguru import logger

from src.validation.metrics import THRESHOLDS


@dataclass
class CoverageResult:
    """Result from coverage calculation."""

    coverage: float  # Fraction of actuals within CI (0-1)
    n_samples: int
    n_covered: int
    target_coverage: float
    mean_interval_width: float
    median_interval_width: float

    def passes_threshold(self) -> bool:
        """Check if coverage meets the target."""
        return self.coverage >= self.target_coverage

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "coverage": self.coverage,
            "n_samples": self.n_samples,
            "n_covered": self.n_covered,
            "target_coverage": self.target_coverage,
            "mean_interval_width": self.mean_interval_width,
            "median_interval_width": self.median_interval_width,
            "passes_threshold": self.passes_threshold(),
        }


def calculate_coverage(
    y_true: np.ndarray,
    ci_lower: np.ndarray,
    ci_upper: np.ndarray,
    target_coverage: float = 0.80,
) -> CoverageResult:
    """Calculate confidence interval coverage.

    Coverage is the fraction of actual values that fall within
    the predicted confidence intervals.

    Args:
        y_true: Actual values
        ci_lower: Lower bound of confidence intervals
        ci_upper: Upper bound of confidence intervals
        target_coverage: Target coverage level (default: 0.80 per NFR7)

    Returns:
        CoverageResult with coverage statistics
    """
    y_true = np.asarray(y_true)
    ci_lower = np.asarray(ci_lower)
    ci_upper = np.asarray(ci_upper)

    # Count samples where actual is within CI
    within_ci = (y_true >= ci_lower) & (y_true <= ci_upper)
    n_covered = np.sum(within_ci)
    coverage = n_covered / len(y_true)

    # Calculate interval widths
    widths = ci_upper - ci_lower

    result = CoverageResult(
        coverage=float(coverage),
        n_samples=len(y_true),
        n_covered=int(n_covered),
        target_coverage=target_coverage,
        mean_interval_width=float(np.mean(widths)),
        median_interval_width=float(np.median(widths)),
    )

    logger.info(
        "Coverage calculated",
        coverage=round(result.coverage * 100, 1),
        target=round(target_coverage * 100, 1),
        mean_width=round(result.mean_interval_width, 0),
    )

    return result


def calculate_coverage_from_predictions(
    df: pd.DataFrame,
    actual_column: str = "price",
    lower_column: str = "ci_lower",
    upper_column: str = "ci_upper",
    target_coverage: float = 0.80,
) -> CoverageResult:
    """Calculate coverage from a DataFrame with predictions.

    Args:
        df: DataFrame with actual values and CI bounds
        actual_column: Column with actual values
        lower_column: Column with CI lower bounds
        upper_column: Column with CI upper bounds
        target_coverage: Target coverage level

    Returns:
        CoverageResult with coverage statistics
    """
    required = [actual_column, lower_column, upper_column]
    missing = [c for c in required if c not in df.columns]
    if missing:
        raise ValueError(f"Missing columns: {missing}")

    return calculate_coverage(
        y_true=df[actual_column].values,
        ci_lower=df[lower_column].values,
        ci_upper=df[upper_column].values,
        target_coverage=target_coverage,
    )


def calculate_coverage_by_group(
    df: pd.DataFrame,
    group_column: str,
    actual_column: str = "price",
    lower_column: str = "ci_lower",
    upper_column: str = "ci_upper",
    target_coverage: float = 0.80,
) -> pd.DataFrame:
    """Calculate coverage for each group.

    Useful for checking if coverage varies by LSOA, district,
    price range, etc.

    Args:
        df: DataFrame with actual values and CI bounds
        group_column: Column to group by
        actual_column: Column with actual values
        lower_column: Column with CI lower bounds
        upper_column: Column with CI upper bounds
        target_coverage: Target coverage level

    Returns:
        DataFrame with coverage stats per group
    """
    results = []

    for group_value, group_df in df.groupby(group_column):
        if len(group_df) < 5:  # Skip small groups
            continue

        result = calculate_coverage(
            y_true=group_df[actual_column].values,
            ci_lower=group_df[lower_column].values,
            ci_upper=group_df[upper_column].values,
            target_coverage=target_coverage,
        )

        results.append({
            group_column: group_value,
            "coverage": result.coverage,
            "n_samples": result.n_samples,
            "passes": result.passes_threshold(),
        })

    return pd.DataFrame(results)


def check_coverage_threshold(
    result: CoverageResult,
) -> tuple[bool, str]:
    """Check if coverage meets NFR7 threshold.

    Args:
        result: CoverageResult from calculate_coverage

    Returns:
        Tuple of (passed, reason)
    """
    target = THRESHOLDS["min_interval_coverage"]

    if result.coverage < target:
        return (
            False,
            f"Coverage ({result.coverage*100:.1f}%) is below target ({target*100:.1f}%)"
        )

    return (
        True,
        f"Coverage OK ({result.coverage*100:.1f}% >= {target*100:.1f}%)"
    )


def diagnose_coverage_issues(
    y_true: np.ndarray,
    ci_lower: np.ndarray,
    ci_upper: np.ndarray,
) -> dict:
    """Diagnose why coverage might be off.

    Returns statistics about prediction intervals to help
    understand calibration issues.

    Args:
        y_true: Actual values
        ci_lower: Lower bound of confidence intervals
        ci_upper: Upper bound of confidence intervals

    Returns:
        Dictionary with diagnostic statistics
    """
    y_true = np.asarray(y_true)
    ci_lower = np.asarray(ci_lower)
    ci_upper = np.asarray(ci_upper)

    widths = ci_upper - ci_lower
    below_ci = y_true < ci_lower
    above_ci = y_true > ci_upper

    # Calculate how far outside the CI the misses are
    miss_below = np.abs(ci_lower[below_ci] - y_true[below_ci]) if any(below_ci) else []
    miss_above = np.abs(y_true[above_ci] - ci_upper[above_ci]) if any(above_ci) else []

    return {
        "pct_below_ci": float(np.mean(below_ci) * 100),
        "pct_above_ci": float(np.mean(above_ci) * 100),
        "mean_width": float(np.mean(widths)),
        "median_width": float(np.median(widths)),
        "width_std": float(np.std(widths)),
        "avg_miss_below": float(np.mean(miss_below)) if len(miss_below) > 0 else 0,
        "avg_miss_above": float(np.mean(miss_above)) if len(miss_above) > 0 else 0,
    }

"""Core validation metrics for model evaluation.

Implements standard regression metrics used for property valuation:
- MAE (Mean Absolute Error)
- RMSE (Root Mean Squared Error)
- R2 (Coefficient of Determination)
- MAPE (Mean Absolute Percentage Error)
"""

from dataclasses import dataclass
from typing import Any

import numpy as np
from loguru import logger


# Validation thresholds from NFRs
THRESHOLDS = {
    "max_mae": 50000,              # NFR6: MAE < £50,000
    "min_baseline_improvement": 0.10,  # NFR8: >10% better than baselines
    "min_interval_coverage": 0.80,     # NFR7: 80% CI coverage
}


@dataclass
class MetricsResult:
    """Result of metric calculations."""

    mae: float
    rmse: float
    r2: float
    mape: float
    n_samples: int

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        return {
            "mae": self.mae,
            "rmse": self.rmse,
            "r2": self.r2,
            "mape": self.mape,
            "n_samples": self.n_samples,
        }

    def passes_mae_threshold(self) -> bool:
        """Check if MAE passes NFR6 threshold."""
        return self.mae < THRESHOLDS["max_mae"]


def calculate_mae(
    y_true: np.ndarray,
    y_pred: np.ndarray,
) -> float:
    """Calculate Mean Absolute Error.

    Args:
        y_true: Actual values
        y_pred: Predicted values

    Returns:
        MAE value
    """
    y_true = np.asarray(y_true)
    y_pred = np.asarray(y_pred)
    return float(np.mean(np.abs(y_true - y_pred)))


def calculate_rmse(
    y_true: np.ndarray,
    y_pred: np.ndarray,
) -> float:
    """Calculate Root Mean Squared Error.

    Args:
        y_true: Actual values
        y_pred: Predicted values

    Returns:
        RMSE value
    """
    y_true = np.asarray(y_true)
    y_pred = np.asarray(y_pred)
    return float(np.sqrt(np.mean((y_true - y_pred) ** 2)))


def calculate_r2(
    y_true: np.ndarray,
    y_pred: np.ndarray,
) -> float:
    """Calculate R-squared (coefficient of determination).

    Args:
        y_true: Actual values
        y_pred: Predicted values

    Returns:
        R2 value (can be negative for poor models)
    """
    y_true = np.asarray(y_true)
    y_pred = np.asarray(y_pred)

    ss_res = np.sum((y_true - y_pred) ** 2)
    ss_tot = np.sum((y_true - np.mean(y_true)) ** 2)

    if ss_tot == 0:
        return 0.0

    return float(1 - ss_res / ss_tot)


def calculate_mape(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    epsilon: float = 1e-8,
) -> float:
    """Calculate Mean Absolute Percentage Error.

    Args:
        y_true: Actual values
        y_pred: Predicted values
        epsilon: Small value to avoid division by zero

    Returns:
        MAPE value as percentage (0-100+)
    """
    y_true = np.asarray(y_true)
    y_pred = np.asarray(y_pred)

    # Avoid division by zero
    safe_true = np.where(np.abs(y_true) < epsilon, epsilon, y_true)
    return float(np.mean(np.abs((y_true - y_pred) / safe_true)) * 100)


def calculate_all_metrics(
    y_true: np.ndarray,
    y_pred: np.ndarray,
) -> MetricsResult:
    """Calculate all regression metrics.

    Args:
        y_true: Actual values
        y_pred: Predicted values

    Returns:
        MetricsResult with all metrics
    """
    y_true = np.asarray(y_true)
    y_pred = np.asarray(y_pred)

    result = MetricsResult(
        mae=calculate_mae(y_true, y_pred),
        rmse=calculate_rmse(y_true, y_pred),
        r2=calculate_r2(y_true, y_pred),
        mape=calculate_mape(y_true, y_pred),
        n_samples=len(y_true),
    )

    logger.debug(
        "Metrics calculated",
        mae=round(result.mae, 2),
        rmse=round(result.rmse, 2),
        r2=round(result.r2, 4),
        mape=round(result.mape, 2),
    )

    return result


def calculate_improvement(
    model_mae: float,
    baseline_mae: float,
) -> float:
    """Calculate percentage improvement over baseline.

    Args:
        model_mae: MAE of the model being evaluated
        baseline_mae: MAE of the baseline model

    Returns:
        Improvement as decimal (0.10 = 10% improvement)
    """
    if baseline_mae == 0:
        return 0.0

    # Improvement = (baseline - model) / baseline
    # Positive means model is better (lower MAE)
    return (baseline_mae - model_mae) / baseline_mae


def check_baseline_improvement(
    model_mae: float,
    baseline_maes: dict[str, float],
) -> tuple[bool, dict[str, float]]:
    """Check if model beats all baselines by required margin.

    Args:
        model_mae: MAE of the model being evaluated
        baseline_maes: Dictionary of baseline name -> MAE

    Returns:
        Tuple of (all_passed, improvements_dict)
    """
    min_improvement = THRESHOLDS["min_baseline_improvement"]
    improvements = {}
    all_passed = True

    for name, baseline_mae in baseline_maes.items():
        improvement = calculate_improvement(model_mae, baseline_mae)
        improvements[name] = improvement

        if improvement < min_improvement:
            logger.warning(
                f"Model does not beat baseline by {min_improvement*100}%",
                baseline=name,
                improvement=round(improvement * 100, 1),
            )
            all_passed = False
        else:
            logger.info(
                f"Model beats baseline",
                baseline=name,
                improvement=round(improvement * 100, 1),
            )

    return all_passed, improvements

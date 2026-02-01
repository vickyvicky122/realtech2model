"""Spatial cross-validation for geographic generalization.

Tests whether the model generalizes to held-out geographic regions.
This validates NFR9: Spatial generalization.
"""

from dataclasses import dataclass
from typing import Generator

import numpy as np
import pandas as pd
from loguru import logger

from src.validation.metrics import calculate_mae, calculate_all_metrics, MetricsResult


@dataclass
class SpatialCVResult:
    """Result from spatial cross-validation."""

    n_folds: int
    fold_maes: list[float]
    mean_mae: float
    std_mae: float
    worst_fold_mae: float
    worst_fold_region: str

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "n_folds": self.n_folds,
            "fold_maes": self.fold_maes,
            "mean_mae": self.mean_mae,
            "std_mae": self.std_mae,
            "worst_fold_mae": self.worst_fold_mae,
            "worst_fold_region": self.worst_fold_region,
        }


def get_spatial_folds(
    df: pd.DataFrame,
    region_column: str = "district",
    n_folds: int = 5,
) -> Generator[tuple[pd.DataFrame, pd.DataFrame, str], None, None]:
    """Generate spatial cross-validation folds.

    Splits data by geographic region (district/borough) to test
    whether the model generalizes to unseen areas.

    Args:
        df: DataFrame with region column
        region_column: Column to split by (district, borough, etc.)
        n_folds: Number of folds

    Yields:
        Tuple of (train_df, test_df, held_out_region)
    """
    if region_column not in df.columns:
        raise ValueError(f"Column '{region_column}' not found in DataFrame")

    regions = df[region_column].unique()
    n_regions = len(regions)

    # Group regions into folds
    np.random.seed(42)
    shuffled_regions = np.random.permutation(regions)
    fold_size = n_regions // n_folds

    for fold_idx in range(n_folds):
        start_idx = fold_idx * fold_size
        if fold_idx == n_folds - 1:
            # Last fold gets remaining regions
            test_regions = shuffled_regions[start_idx:]
        else:
            test_regions = shuffled_regions[start_idx:start_idx + fold_size]

        # Create test and train masks
        test_mask = df[region_column].isin(test_regions)
        train_df = df[~test_mask].copy()
        test_df = df[test_mask].copy()

        region_str = ", ".join(test_regions[:3])
        if len(test_regions) > 3:
            region_str += f"... ({len(test_regions)} regions)"

        logger.debug(
            f"Spatial fold {fold_idx + 1}/{n_folds}",
            train_size=len(train_df),
            test_size=len(test_df),
            test_regions=region_str,
        )

        yield train_df, test_df, region_str


def run_spatial_cv(
    df: pd.DataFrame,
    model_class: type,
    region_column: str = "district",
    n_folds: int = 5,
    target_column: str = "price",
) -> SpatialCVResult:
    """Run spatial cross-validation on a model.

    Args:
        df: Full dataset with features and target
        model_class: Model class with fit() and predict_price() methods
        region_column: Column to split by
        n_folds: Number of folds
        target_column: Target column name

    Returns:
        SpatialCVResult with fold-level and aggregate metrics
    """
    logger.info(
        "Running spatial cross-validation",
        n_folds=n_folds,
        region_column=region_column,
    )

    fold_maes = []
    fold_regions = []

    for train_df, test_df, region in get_spatial_folds(df, region_column, n_folds):
        # Fit model on training data
        model = model_class()
        model.fit(train_df)

        # Predict on test data
        y_true = test_df[target_column].values
        y_pred = model.predict_price(test_df)

        mae = calculate_mae(y_true, y_pred)
        fold_maes.append(mae)
        fold_regions.append(region)

        logger.info(f"Fold MAE: {mae:.2f} (held out: {region})")

    # Find worst fold
    worst_idx = np.argmax(fold_maes)

    result = SpatialCVResult(
        n_folds=n_folds,
        fold_maes=fold_maes,
        mean_mae=float(np.mean(fold_maes)),
        std_mae=float(np.std(fold_maes)),
        worst_fold_mae=fold_maes[worst_idx],
        worst_fold_region=fold_regions[worst_idx],
    )

    logger.info(
        "Spatial CV complete",
        mean_mae=round(result.mean_mae, 2),
        std_mae=round(result.std_mae, 2),
        worst_fold=round(result.worst_fold_mae, 2),
    )

    return result


def check_spatial_generalization(
    result: SpatialCVResult,
    max_mae_ratio: float = 1.5,
) -> tuple[bool, str]:
    """Check if model generalizes spatially.

    Args:
        result: SpatialCVResult from run_spatial_cv
        max_mae_ratio: Maximum ratio of worst fold to mean MAE

    Returns:
        Tuple of (passed, reason)
    """
    ratio = result.worst_fold_mae / result.mean_mae if result.mean_mae > 0 else 0

    if ratio > max_mae_ratio:
        return (
            False,
            f"Worst fold MAE ({result.worst_fold_mae:.0f}) is {ratio:.1f}x "
            f"the mean ({result.mean_mae:.0f}). Region: {result.worst_fold_region}"
        )

    return (True, f"Spatial generalization OK (worst/mean ratio: {ratio:.2f})")

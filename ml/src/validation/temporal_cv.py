"""Temporal cross-validation for forward prediction.

Tests whether the model can predict future prices when trained
on historical data. This validates NFR10: Temporal generalization.
"""

from dataclasses import dataclass

import numpy as np
import pandas as pd
from loguru import logger

from src.validation.metrics import calculate_mae, calculate_all_metrics, MetricsResult


@dataclass
class TemporalCVResult:
    """Result from temporal cross-validation."""

    train_years: list[int]
    test_year: int
    train_size: int
    test_size: int
    mae: float
    rmse: float
    r2: float

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "train_years": self.train_years,
            "test_year": self.test_year,
            "train_size": self.train_size,
            "test_size": self.test_size,
            "mae": self.mae,
            "rmse": self.rmse,
            "r2": self.r2,
        }


def temporal_train_test_split(
    df: pd.DataFrame,
    test_year: int | None = None,
    year_column: str = "year",
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Split data temporally - train on past, test on future.

    Args:
        df: DataFrame with year column
        test_year: Year to hold out for testing (default: most recent)
        year_column: Column containing year

    Returns:
        Tuple of (train_df, test_df)
    """
    if year_column not in df.columns:
        raise ValueError(f"Column '{year_column}' not found in DataFrame")

    years = sorted(df[year_column].unique())

    if test_year is None:
        test_year = max(years)

    train_df = df[df[year_column] < test_year].copy()
    test_df = df[df[year_column] == test_year].copy()

    logger.info(
        "Temporal split",
        train_years=[y for y in years if y < test_year],
        test_year=test_year,
        train_size=len(train_df),
        test_size=len(test_df),
    )

    return train_df, test_df


def run_temporal_cv(
    df: pd.DataFrame,
    model_class: type,
    test_year: int | None = None,
    year_column: str = "year",
    target_column: str = "price",
) -> TemporalCVResult:
    """Run temporal cross-validation on a model.

    Trains on historical data and tests on future data to verify
    the model can predict forward in time.

    Args:
        df: Full dataset with features and target
        model_class: Model class with fit() and predict_price() methods
        test_year: Year to hold out for testing
        year_column: Column containing year
        target_column: Target column name

    Returns:
        TemporalCVResult with metrics
    """
    logger.info("Running temporal cross-validation")

    # Split data
    train_df, test_df = temporal_train_test_split(df, test_year, year_column)

    if len(test_df) == 0:
        raise ValueError(f"No test data found for year {test_year}")

    # Fit model on training data
    model = model_class()
    model.fit(train_df)

    # Predict on test data
    y_true = test_df[target_column].values
    y_pred = model.predict_price(test_df)

    metrics = calculate_all_metrics(y_true, y_pred)

    train_years = sorted(train_df[year_column].unique())
    actual_test_year = test_df[year_column].iloc[0]

    result = TemporalCVResult(
        train_years=list(map(int, train_years)),
        test_year=int(actual_test_year),
        train_size=len(train_df),
        test_size=len(test_df),
        mae=metrics.mae,
        rmse=metrics.rmse,
        r2=metrics.r2,
    )

    logger.info(
        "Temporal CV complete",
        train_years=result.train_years,
        test_year=result.test_year,
        mae=round(result.mae, 2),
        r2=round(result.r2, 4),
    )

    return result


def run_expanding_window_cv(
    df: pd.DataFrame,
    model_class: type,
    min_train_years: int = 2,
    year_column: str = "year",
    target_column: str = "price",
) -> list[TemporalCVResult]:
    """Run expanding window temporal cross-validation.

    Repeatedly trains on all years up to t and tests on year t+1.
    This simulates how the model would perform in production
    with quarterly updates.

    Args:
        df: Full dataset with features and target
        model_class: Model class with fit() and predict_price() methods
        min_train_years: Minimum years of data to train on
        year_column: Column containing year
        target_column: Target column name

    Returns:
        List of TemporalCVResult for each window
    """
    logger.info("Running expanding window temporal CV")

    years = sorted(df[year_column].unique())
    results = []

    for i in range(min_train_years, len(years)):
        test_year = years[i]

        # Train on all years before test_year
        train_df = df[df[year_column] < test_year].copy()
        test_df = df[df[year_column] == test_year].copy()

        if len(test_df) == 0:
            continue

        # Fit model
        model = model_class()
        model.fit(train_df)

        # Evaluate
        y_true = test_df[target_column].values
        y_pred = model.predict_price(test_df)
        metrics = calculate_all_metrics(y_true, y_pred)

        train_years = sorted(train_df[year_column].unique())

        result = TemporalCVResult(
            train_years=list(map(int, train_years)),
            test_year=int(test_year),
            train_size=len(train_df),
            test_size=len(test_df),
            mae=metrics.mae,
            rmse=metrics.rmse,
            r2=metrics.r2,
        )
        results.append(result)

        logger.debug(
            f"Window {i - min_train_years + 1}: "
            f"Train {train_years} -> Test {test_year}, MAE={metrics.mae:.0f}"
        )

    logger.info(
        "Expanding window CV complete",
        n_windows=len(results),
        avg_mae=round(np.mean([r.mae for r in results]), 2),
    )

    return results


def check_temporal_generalization(
    result: TemporalCVResult,
    max_mae: float = 50000,
) -> tuple[bool, str]:
    """Check if model generalizes temporally.

    Args:
        result: TemporalCVResult from run_temporal_cv
        max_mae: Maximum acceptable MAE

    Returns:
        Tuple of (passed, reason)
    """
    if result.mae > max_mae:
        return (
            False,
            f"Temporal CV MAE ({result.mae:.0f}) exceeds threshold ({max_mae:.0f})"
        )

    return (True, f"Temporal generalization OK (MAE: {result.mae:.0f})")

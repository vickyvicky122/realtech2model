"""Baseline models for comparison.

Implements simple baseline models to compare against the ensemble:
- MeanBaseline: Predicts the mean price
- HedonicBaseline: Linear regression with property features only
- KNNBaseline: K-nearest neighbors using spatial features
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any

import numpy as np
import pandas as pd
from loguru import logger
from sklearn.linear_model import LinearRegression
from sklearn.neighbors import KNeighborsRegressor


class BaselineModel(ABC):
    """Abstract base class for baseline models."""

    @abstractmethod
    def fit(self, df: pd.DataFrame) -> "BaselineModel":
        """Fit the baseline model."""
        pass

    @abstractmethod
    def predict(self, df: pd.DataFrame) -> np.ndarray:
        """Generate predictions."""
        pass

    @property
    @abstractmethod
    def name(self) -> str:
        """Model name for logging."""
        pass


@dataclass
class MeanBaseline(BaselineModel):
    """Predicts the mean price for all samples.

    The simplest possible baseline - any reasonable model
    should beat this easily.
    """

    target_column: str = "price"
    mean_: float | None = field(default=None, init=False)

    def fit(self, df: pd.DataFrame) -> "MeanBaseline":
        """Fit by calculating mean price."""
        self.mean_ = df[self.target_column].mean()
        logger.debug(f"MeanBaseline fitted: mean={self.mean_:.2f}")
        return self

    def predict(self, df: pd.DataFrame) -> np.ndarray:
        """Predict mean for all samples."""
        if self.mean_ is None:
            raise ValueError("Model not fitted")
        return np.full(len(df), self.mean_)

    @property
    def name(self) -> str:
        return "mean"


@dataclass
class HedonicBaseline(BaselineModel):
    """Linear regression using only hedonic (property) features.

    Uses property type, tenure, and new_build as features.
    Tests whether spatial/temporal features add value.
    """

    target_column: str = "log_price"
    feature_columns: list[str] = field(default_factory=lambda: [
        "property_type_D",
        "property_type_S",
        "property_type_T",
        "property_type_F",
        "property_type_O",
        "is_freehold",
        "is_new_build",
    ])
    model_: LinearRegression | None = field(default=None, init=False)

    def fit(self, df: pd.DataFrame) -> "HedonicBaseline":
        """Fit linear regression on hedonic features."""
        # Filter to available features
        available = [c for c in self.feature_columns if c in df.columns]
        if not available:
            raise ValueError("No hedonic features found in DataFrame")

        X = df[available].values
        y = df[self.target_column].values

        self.model_ = LinearRegression()
        self.model_.fit(X, y)
        self._fitted_features = available

        logger.debug(f"HedonicBaseline fitted: {len(available)} features")
        return self

    def predict(self, df: pd.DataFrame) -> np.ndarray:
        """Predict using linear regression."""
        if self.model_ is None:
            raise ValueError("Model not fitted")

        X = df[self._fitted_features].values
        log_pred = self.model_.predict(X)
        # Return in original price scale
        return np.expm1(log_pred)

    @property
    def name(self) -> str:
        return "hedonic"


@dataclass
class KNNBaseline(BaselineModel):
    """K-nearest neighbors using spatial features.

    Uses LSOA-level features to find similar areas
    and predict based on their prices.
    """

    k: int = 5
    target_column: str = "log_price"
    feature_columns: list[str] = field(default_factory=lambda: [
        "lsoa_median_price",
        "lsoa_transaction_count",
        "district_encoded",
    ])
    model_: KNeighborsRegressor | None = field(default=None, init=False)

    def fit(self, df: pd.DataFrame) -> "KNNBaseline":
        """Fit KNN on spatial features."""
        available = [c for c in self.feature_columns if c in df.columns]
        if not available:
            raise ValueError("No spatial features found in DataFrame")

        X = df[available].values
        y = df[self.target_column].values

        # Handle NaN values
        mask = ~np.isnan(X).any(axis=1) & ~np.isnan(y)
        X = X[mask]
        y = y[mask]

        self.model_ = KNeighborsRegressor(n_neighbors=min(self.k, len(X) - 1))
        self.model_.fit(X, y)
        self._fitted_features = available

        logger.debug(f"KNNBaseline fitted: k={self.k}, {len(available)} features")
        return self

    def predict(self, df: pd.DataFrame) -> np.ndarray:
        """Predict using KNN."""
        if self.model_ is None:
            raise ValueError("Model not fitted")

        X = df[self._fitted_features].values

        # Handle NaN values with fallback
        predictions = []
        for i in range(len(X)):
            if np.isnan(X[i]).any():
                # Fallback to mean
                predictions.append(np.mean(df[self.target_column]))
            else:
                log_pred = self.model_.predict(X[i:i+1])[0]
                predictions.append(np.expm1(log_pred))

        return np.array(predictions)

    @property
    def name(self) -> str:
        return "knn"


@dataclass
class LSOAMeanBaseline(BaselineModel):
    """Predicts the LSOA mean price for each sample.

    A strong baseline that tests whether individual transaction
    features add value beyond LSOA-level predictions.
    """

    target_column: str = "price"
    lsoa_means_: dict[str, float] | None = field(default=None, init=False)
    global_mean_: float | None = field(default=None, init=False)

    def fit(self, df: pd.DataFrame) -> "LSOAMeanBaseline":
        """Fit by calculating mean price per LSOA."""
        self.lsoa_means_ = df.groupby("lsoa_code")[self.target_column].mean().to_dict()
        self.global_mean_ = df[self.target_column].mean()
        logger.debug(f"LSOAMeanBaseline fitted: {len(self.lsoa_means_)} LSOAs")
        return self

    def predict(self, df: pd.DataFrame) -> np.ndarray:
        """Predict LSOA mean for each sample."""
        if self.lsoa_means_ is None:
            raise ValueError("Model not fitted")

        predictions = []
        for lsoa in df["lsoa_code"]:
            if lsoa in self.lsoa_means_:
                predictions.append(self.lsoa_means_[lsoa])
            else:
                predictions.append(self.global_mean_)

        return np.array(predictions)

    @property
    def name(self) -> str:
        return "lsoa_mean"


def get_all_baselines() -> list[BaselineModel]:
    """Get all baseline models for comparison.

    Returns:
        List of baseline model instances
    """
    return [
        MeanBaseline(),
        HedonicBaseline(),
        KNNBaseline(),
        LSOAMeanBaseline(),
    ]


def evaluate_baselines(
    train_df: pd.DataFrame,
    test_df: pd.DataFrame,
    target_column: str = "price",
) -> dict[str, float]:
    """Evaluate all baselines and return their MAEs.

    Args:
        train_df: Training data
        test_df: Test data
        target_column: Column to predict

    Returns:
        Dictionary of baseline name -> MAE
    """
    from src.validation.metrics import calculate_mae

    results = {}
    y_true = test_df[target_column].values

    for baseline in get_all_baselines():
        try:
            baseline.fit(train_df)
            y_pred = baseline.predict(test_df)
            mae = calculate_mae(y_true, y_pred)
            results[baseline.name] = mae
            logger.info(f"Baseline {baseline.name}: MAE={mae:.2f}")
        except Exception as e:
            logger.warning(f"Failed to evaluate baseline {baseline.name}: {e}")

    return results

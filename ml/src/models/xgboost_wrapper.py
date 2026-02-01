"""XGBoost model wrapper for property price prediction.

Provides a scikit-learn compatible wrapper around XGBoost with
sensible defaults for property valuation.
"""

from dataclasses import dataclass, field
from typing import Any

import numpy as np
import pandas as pd
from loguru import logger
from xgboost import XGBRegressor


# Default feature columns for the model
DEFAULT_FEATURE_COLUMNS = [
    # Hedonic features
    "property_type_D",
    "property_type_S",
    "property_type_T",
    "property_type_F",
    "property_type_O",
    "is_freehold",
    "is_new_build",
    # Temporal features
    "year",
    "month",
    "quarter",
    "day_of_week",
    "is_weekend",
    "days_since_2000",
    # Spatial features
    "lsoa_median_price",
    "lsoa_mean_price",
    "lsoa_transaction_count",
    "lsoa_price_std",
    "price_vs_lsoa_median",
    "district_median_price",
    "district_transaction_count",
    "district_encoded",
]


@dataclass
class XGBoostConfig:
    """Configuration for XGBoost model hyperparameters."""

    n_estimators: int = 500
    max_depth: int = 6
    learning_rate: float = 0.05
    subsample: float = 0.8
    colsample_bytree: float = 0.8
    min_child_weight: int = 5
    reg_alpha: float = 0.1
    reg_lambda: float = 1.0
    random_state: int = 42
    n_jobs: int = -1
    early_stopping_rounds: int | None = 50
    verbosity: int = 0

    def to_dict(self) -> dict[str, Any]:
        """Convert config to dictionary for XGBRegressor."""
        return {
            "n_estimators": self.n_estimators,
            "max_depth": self.max_depth,
            "learning_rate": self.learning_rate,
            "subsample": self.subsample,
            "colsample_bytree": self.colsample_bytree,
            "min_child_weight": self.min_child_weight,
            "reg_alpha": self.reg_alpha,
            "reg_lambda": self.reg_lambda,
            "random_state": self.random_state,
            "n_jobs": self.n_jobs,
            "verbosity": self.verbosity,
        }


@dataclass
class XGBoostWrapper:
    """XGBoost wrapper for property price prediction.

    Attributes:
        config: XGBoost hyperparameter configuration
        feature_columns: List of feature column names
        target_column: Name of target column (default: "log_price")
        model_: Fitted XGBRegressor (set after fit)
        feature_importances_: Feature importance scores (set after fit)
    """

    config: XGBoostConfig = field(default_factory=XGBoostConfig)
    feature_columns: list[str] = field(default_factory=lambda: DEFAULT_FEATURE_COLUMNS.copy())
    target_column: str = "log_price"
    model_: XGBRegressor | None = field(default=None, init=False, repr=False)
    feature_importances_: dict[str, float] | None = field(default=None, init=False)

    def fit(
        self,
        df: pd.DataFrame,
        eval_df: pd.DataFrame | None = None,
    ) -> "XGBoostWrapper":
        """Fit the XGBoost model on training data.

        Args:
            df: Training DataFrame with feature columns and target
            eval_df: Optional evaluation DataFrame for early stopping

        Returns:
            Self for method chaining
        """
        logger.info(
            "Training XGBoost model",
            n_samples=len(df),
            n_features=len(self.feature_columns),
        )

        # Validate required columns
        missing_features = [c for c in self.feature_columns if c not in df.columns]
        if missing_features:
            raise ValueError(f"Missing feature columns: {missing_features}")
        if self.target_column not in df.columns:
            raise ValueError(f"Missing target column: {self.target_column}")

        # Prepare training data
        X_train = df[self.feature_columns].values
        y_train = df[self.target_column].values

        # Initialize model
        self.model_ = XGBRegressor(**self.config.to_dict())

        # Fit with or without early stopping
        if eval_df is not None and self.config.early_stopping_rounds:
            X_eval = eval_df[self.feature_columns].values
            y_eval = eval_df[self.target_column].values
            self.model_.set_params(early_stopping_rounds=self.config.early_stopping_rounds)
            self.model_.fit(
                X_train,
                y_train,
                eval_set=[(X_eval, y_eval)],
                verbose=False,
            )
            logger.info(
                "XGBoost trained with early stopping",
                best_iteration=self.model_.best_iteration,
            )
        else:
            self.model_.fit(X_train, y_train)
            logger.info("XGBoost trained", n_estimators=self.config.n_estimators)

        # Store feature importances
        self.feature_importances_ = dict(
            zip(self.feature_columns, self.model_.feature_importances_)
        )

        return self

    def predict(self, df: pd.DataFrame) -> np.ndarray:
        """Predict log prices for given features.

        Args:
            df: DataFrame with feature columns

        Returns:
            Array of predicted log prices
        """
        if self.model_ is None:
            raise ValueError("Model not fitted. Call fit() first.")

        # Validate features
        missing_features = [c for c in self.feature_columns if c not in df.columns]
        if missing_features:
            raise ValueError(f"Missing feature columns: {missing_features}")

        X = df[self.feature_columns].values
        return self.model_.predict(X)

    def predict_price(self, df: pd.DataFrame) -> np.ndarray:
        """Predict actual prices (inverse of log transform).

        Args:
            df: DataFrame with feature columns

        Returns:
            Array of predicted prices in original scale
        """
        log_predictions = self.predict(df)
        # Use expm1 since log_price is log1p(price)
        return np.expm1(log_predictions)

    def get_top_features(self, n: int = 10) -> list[tuple[str, float]]:
        """Get top N features by importance.

        Args:
            n: Number of features to return

        Returns:
            List of (feature_name, importance) tuples sorted by importance
        """
        if self.feature_importances_ is None:
            raise ValueError("Model not fitted. Call fit() first.")

        sorted_features = sorted(
            self.feature_importances_.items(),
            key=lambda x: x[1],
            reverse=True,
        )
        return sorted_features[:n]

    @property
    def is_fitted(self) -> bool:
        """Check if model has been fitted."""
        return self.model_ is not None

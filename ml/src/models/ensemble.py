"""Ensemble model combining XGBoost and spatial predictions.

The ensemble combines:
- XGBoost: Captures non-linear feature interactions
- Spatial model: Captures location-based price patterns

Final prediction is a weighted combination, with spatial variance
used for confidence interval calculation.
"""

from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from loguru import logger

from src.models.spatial_model import SpatialModel
from src.models.xgboost_wrapper import XGBoostWrapper


@dataclass
class PredictionResult:
    """Result of ensemble prediction for a single sample."""

    predicted_log_price: float
    predicted_price: float
    confidence_interval_lower: float
    confidence_interval_upper: float
    confidence: float
    xgb_contribution: float
    spatial_contribution: float


@dataclass
class EnsembleModel:
    """Ensemble model combining XGBoost and spatial predictions.

    Attributes:
        xgb_weight: Weight for XGBoost predictions (0-1)
        spatial_weight: Weight for spatial predictions (1 - xgb_weight)
        confidence_level: Coverage level for confidence intervals (default 0.8)
        version: Model version string
        xgboost_: Fitted XGBoostWrapper (set after fit)
        spatial_: Fitted SpatialModel (set after fit)
        train_metrics_: Training metrics (set after fit)
    """

    xgb_weight: float = 0.7
    spatial_weight: float = 0.3
    confidence_level: float = 0.8
    version: str = ""
    xgboost_: XGBoostWrapper | None = field(default=None, init=False, repr=False)
    spatial_: SpatialModel | None = field(default=None, init=False, repr=False)
    train_metrics_: dict[str, float] | None = field(default=None, init=False)

    def __post_init__(self) -> None:
        """Validate weights sum to 1."""
        if not np.isclose(self.xgb_weight + self.spatial_weight, 1.0):
            # Normalize weights
            total = self.xgb_weight + self.spatial_weight
            self.xgb_weight = self.xgb_weight / total
            self.spatial_weight = self.spatial_weight / total

        if not self.version:
            self.version = f"v1_{datetime.now().strftime('%Y%m%d')}"

    def fit(
        self,
        df: pd.DataFrame,
        eval_df: pd.DataFrame | None = None,
    ) -> "EnsembleModel":
        """Fit both component models.

        Args:
            df: Training DataFrame with features and target
            eval_df: Optional evaluation DataFrame for XGBoost early stopping

        Returns:
            Self for method chaining
        """
        logger.info(
            "Training ensemble model",
            version=self.version,
            n_samples=len(df),
            xgb_weight=self.xgb_weight,
            spatial_weight=self.spatial_weight,
        )

        # Fit XGBoost
        self.xgboost_ = XGBoostWrapper()
        self.xgboost_.fit(df, eval_df)

        # Fit spatial model
        self.spatial_ = SpatialModel()
        self.spatial_.fit(df)

        # Calculate training metrics
        self._compute_train_metrics(df)

        logger.info(
            "Ensemble model trained",
            train_mae=self.train_metrics_.get("mae"),
            train_rmse=self.train_metrics_.get("rmse"),
            train_r2=self.train_metrics_.get("r2"),
        )

        return self

    def _compute_train_metrics(self, df: pd.DataFrame) -> None:
        """Compute training metrics."""
        predictions = self.predict(df)
        actuals = df["log_price"].values

        residuals = actuals - predictions
        self.train_metrics_ = {
            "mae": np.mean(np.abs(residuals)),
            "rmse": np.sqrt(np.mean(residuals ** 2)),
            "r2": 1 - np.var(residuals) / np.var(actuals),
            "n_samples": len(df),
        }

    def predict(self, df: pd.DataFrame) -> np.ndarray:
        """Predict log prices using weighted ensemble.

        Args:
            df: DataFrame with feature columns and lsoa_code

        Returns:
            Array of predicted log prices
        """
        if not self.is_fitted:
            raise ValueError("Model not fitted. Call fit() first.")

        # Get component predictions
        xgb_pred = self.xgboost_.predict(df)
        spatial_pred = self.spatial_.predict(df)

        # Weighted combination
        return self.xgb_weight * xgb_pred + self.spatial_weight * spatial_pred

    def predict_price(self, df: pd.DataFrame) -> np.ndarray:
        """Predict prices in original scale.

        Args:
            df: DataFrame with feature columns and lsoa_code

        Returns:
            Array of predicted prices
        """
        log_predictions = self.predict(df)
        return np.expm1(log_predictions)

    def predict_with_confidence(
        self,
        df: pd.DataFrame,
    ) -> list[PredictionResult]:
        """Predict with confidence intervals.

        Args:
            df: DataFrame with feature columns and lsoa_code

        Returns:
            List of PredictionResult objects
        """
        if not self.is_fitted:
            raise ValueError("Model not fitted. Call fit() first.")

        # Get predictions
        xgb_pred = self.xgboost_.predict(df)
        spatial_pred = self.spatial_.predict(df)
        ensemble_pred = self.xgb_weight * xgb_pred + self.spatial_weight * spatial_pred

        # Get variance from spatial model
        spatial_var = self.spatial_.predict_variance(df)

        # Calculate confidence interval width
        # Using normal approximation: z * sqrt(variance)
        # For 80% coverage, z ≈ 1.28
        z_score = 1.28 if self.confidence_level == 0.8 else 1.96
        interval_width = z_score * np.sqrt(spatial_var)

        results = []
        for i in range(len(df)):
            log_price = ensemble_pred[i]
            price = np.expm1(log_price)

            # Confidence interval in log space, then transform
            log_lower = log_price - interval_width[i]
            log_upper = log_price + interval_width[i]
            price_lower = np.expm1(log_lower)
            price_upper = np.expm1(log_upper)

            # Confidence from spatial model
            lsoa_code = df.iloc[i]["lsoa_code"]
            confidence = self.spatial_.get_lsoa_confidence(lsoa_code)

            results.append(PredictionResult(
                predicted_log_price=log_price,
                predicted_price=price,
                confidence_interval_lower=price_lower,
                confidence_interval_upper=price_upper,
                confidence=confidence,
                xgb_contribution=xgb_pred[i],
                spatial_contribution=spatial_pred[i],
            ))

        return results

    def predict_lsoa_summary(self, lsoa_code: str) -> dict[str, Any] | None:
        """Get prediction summary for a specific LSOA.

        Args:
            lsoa_code: LSOA code to predict for

        Returns:
            Dictionary with prediction, confidence, and interval
        """
        if not self.is_fitted:
            return None

        stats = self.spatial_.get_lsoa_stats(lsoa_code)
        if stats is None:
            return None

        confidence = self.spatial_.get_lsoa_confidence(lsoa_code)

        # For LSOA-level prediction, use spatial mean directly
        # (no features needed since we're predicting area average)
        log_price = stats.mean_log_price
        price = np.expm1(log_price)

        # Confidence interval
        z_score = 1.28 if self.confidence_level == 0.8 else 1.96
        interval_width = z_score * stats.std_log_price
        price_lower = np.expm1(log_price - interval_width)
        price_upper = np.expm1(log_price + interval_width)

        return {
            "lsoa_code": lsoa_code,
            "predicted_price": round(price),
            "confidence_interval": [round(price_lower), round(price_upper)],
            "confidence": round(confidence, 2),
            "sample_count": stats.count,
        }

    def save(self, path: Path | str) -> None:
        """Save the ensemble model to disk.

        Args:
            path: Output file path
        """
        if not self.is_fitted:
            raise ValueError("Model not fitted. Call fit() first.")

        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)

        model_data = {
            "version": self.version,
            "xgb_weight": self.xgb_weight,
            "spatial_weight": self.spatial_weight,
            "confidence_level": self.confidence_level,
            "xgboost": self.xgboost_,
            "spatial": self.spatial_,
            "train_metrics": self.train_metrics_,
            "feature_columns": self.xgboost_.feature_columns,
        }

        joblib.dump(model_data, path)
        logger.info("Model saved", path=str(path), version=self.version)

    @property
    def is_fitted(self) -> bool:
        """Check if model has been fitted."""
        return (
            self.xgboost_ is not None
            and self.spatial_ is not None
            and self.xgboost_.is_fitted
            and self.spatial_.is_fitted
        )

    @property
    def feature_columns(self) -> list[str]:
        """Get feature column names."""
        if self.xgboost_ is None:
            return []
        return self.xgboost_.feature_columns

    @classmethod
    def load(cls, path: Path | str, validate: bool = True) -> "EnsembleModel":
        """Load an ensemble model from disk.

        Args:
            path: Model file path
            validate: Whether to validate the loaded model structure

        Returns:
            Loaded EnsembleModel

        Raises:
            ValueError: If model file is invalid or corrupted
            FileNotFoundError: If model file doesn't exist
        """
        path = Path(path)

        if not path.exists():
            raise FileNotFoundError(f"Model file not found: {path}")

        # Load with validation
        try:
            model_data = joblib.load(path)
        except Exception as e:
            raise ValueError(f"Failed to load model file: {e}") from e

        # Validate required keys
        required_keys = ["version", "xgb_weight", "spatial_weight", "xgboost", "spatial"]
        missing_keys = [k for k in required_keys if k not in model_data]
        if missing_keys:
            raise ValueError(f"Invalid model file - missing keys: {missing_keys}")

        # Validate model structure
        if validate:
            _validate_loaded_model(model_data)

        model = cls(
            xgb_weight=model_data["xgb_weight"],
            spatial_weight=model_data["spatial_weight"],
            confidence_level=model_data.get("confidence_level", 0.8),
            version=model_data["version"],
        )
        model.xgboost_ = model_data["xgboost"]
        model.spatial_ = model_data["spatial"]
        model.train_metrics_ = model_data.get("train_metrics")

        logger.info("Model loaded", path=str(path), version=model.version)
        return model


def _validate_loaded_model(model_data: dict[str, Any]) -> None:
    """Validate loaded model structure.

    Args:
        model_data: Loaded model dictionary

    Raises:
        ValueError: If model structure is invalid
    """
    # Validate version format
    version = model_data.get("version", "")
    if not isinstance(version, str) or not version:
        raise ValueError("Invalid model version")

    # Validate weights are valid numbers
    xgb_weight = model_data.get("xgb_weight")
    spatial_weight = model_data.get("spatial_weight")
    if not isinstance(xgb_weight, (int, float)) or not isinstance(spatial_weight, (int, float)):
        raise ValueError("Invalid model weights")

    # Validate xgboost model has required attributes
    xgboost = model_data.get("xgboost")
    if xgboost is None or not hasattr(xgboost, "predict"):
        raise ValueError("Invalid XGBoost model component")

    # Validate spatial model has required attributes
    spatial = model_data.get("spatial")
    if spatial is None or not hasattr(spatial, "predict"):
        raise ValueError("Invalid spatial model component")

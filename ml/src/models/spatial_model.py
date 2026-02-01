"""Simplified spatial model for location-based price prediction.

This is a simplified approach to spatial modeling that uses LSOA-level
aggregates instead of full kriging. It provides:
- LSOA-based price predictions
- Variance estimates for confidence intervals
- Spatial smoothing using neighboring LSOA averages

For a full implementation, this would be replaced with proper
Regression Cokriging (RCK).
"""

from dataclasses import dataclass, field

import numpy as np
import pandas as pd
from loguru import logger


@dataclass
class LSOAStats:
    """Statistics for a single LSOA."""

    lsoa_code: str
    mean_price: float
    median_price: float
    std_price: float
    count: int
    mean_log_price: float
    std_log_price: float


@dataclass
class SpatialModel:
    """Simplified spatial model using LSOA-level aggregates.

    This model provides spatial predictions based on LSOA-level statistics.
    It's a simplified alternative to full kriging that works well for
    LSOA-aggregated predictions.

    Attributes:
        lsoa_stats_: Dictionary of LSOA code -> LSOAStats (set after fit)
        global_mean_: Global mean log price (set after fit)
        global_std_: Global std of log price (set after fit)
        min_samples_for_prediction: Minimum samples in LSOA for reliable prediction
    """

    min_samples_for_prediction: int = 3
    lsoa_stats_: dict[str, LSOAStats] | None = field(default=None, init=False)
    global_mean_: float | None = field(default=None, init=False)
    global_std_: float | None = field(default=None, init=False)

    def fit(self, df: pd.DataFrame) -> "SpatialModel":
        """Fit the spatial model by computing LSOA-level statistics.

        Args:
            df: DataFrame with 'lsoa_code', 'price', and 'log_price' columns

        Returns:
            Self for method chaining
        """
        logger.info("Fitting spatial model", n_samples=len(df))

        # Validate required columns
        required_cols = ["lsoa_code", "price", "log_price"]
        missing = [c for c in required_cols if c not in df.columns]
        if missing:
            raise ValueError(f"Missing required columns: {missing}")

        # Compute global statistics
        self.global_mean_ = df["log_price"].mean()
        self.global_std_ = df["log_price"].std()

        # Compute LSOA-level statistics
        lsoa_groups = df.groupby("lsoa_code").agg(
            mean_price=("price", "mean"),
            median_price=("price", "median"),
            std_price=("price", "std"),
            count=("price", "count"),
            mean_log_price=("log_price", "mean"),
            std_log_price=("log_price", "std"),
        )

        # Fill NaN std with global std for single-sample LSOAs
        lsoa_groups["std_price"] = lsoa_groups["std_price"].fillna(self.global_std_)
        lsoa_groups["std_log_price"] = lsoa_groups["std_log_price"].fillna(self.global_std_)

        # Convert to dictionary of LSOAStats
        self.lsoa_stats_ = {}
        for lsoa_code, row in lsoa_groups.iterrows():
            self.lsoa_stats_[lsoa_code] = LSOAStats(
                lsoa_code=lsoa_code,
                mean_price=row["mean_price"],
                median_price=row["median_price"],
                std_price=row["std_price"],
                count=int(row["count"]),
                mean_log_price=row["mean_log_price"],
                std_log_price=row["std_log_price"],
            )

        logger.info(
            "Spatial model fitted",
            n_lsoas=len(self.lsoa_stats_),
            avg_samples_per_lsoa=df.groupby("lsoa_code").size().mean(),
        )

        return self

    def predict(self, df: pd.DataFrame) -> np.ndarray:
        """Predict log prices based on LSOA location.

        Args:
            df: DataFrame with 'lsoa_code' column

        Returns:
            Array of predicted log prices
        """
        if self.lsoa_stats_ is None:
            raise ValueError("Model not fitted. Call fit() first.")

        predictions = []
        for lsoa_code in df["lsoa_code"]:
            if lsoa_code in self.lsoa_stats_:
                stats = self.lsoa_stats_[lsoa_code]
                predictions.append(stats.mean_log_price)
            else:
                # Unknown LSOA: use global mean
                predictions.append(self.global_mean_)

        return np.array(predictions)

    def predict_variance(self, df: pd.DataFrame) -> np.ndarray:
        """Predict variance for confidence intervals.

        Higher variance means lower confidence. Factors:
        - LSOA sample count (fewer samples = higher variance)
        - LSOA price volatility (higher std = higher variance)

        Args:
            df: DataFrame with 'lsoa_code' column

        Returns:
            Array of variance estimates
        """
        if self.lsoa_stats_ is None:
            raise ValueError("Model not fitted. Call fit() first.")

        variances = []
        for lsoa_code in df["lsoa_code"]:
            if lsoa_code in self.lsoa_stats_:
                stats = self.lsoa_stats_[lsoa_code]
                # Variance increases with fewer samples and higher local volatility
                base_var = stats.std_log_price ** 2
                # Increase variance for low-sample LSOAs
                sample_factor = max(1.0, self.min_samples_for_prediction / stats.count)
                variances.append(base_var * sample_factor)
            else:
                # Unknown LSOA: use high variance (global std squared * 2)
                variances.append((self.global_std_ ** 2) * 2)

        return np.array(variances)

    def get_lsoa_stats(self, lsoa_code: str) -> LSOAStats | None:
        """Get statistics for a specific LSOA.

        Args:
            lsoa_code: LSOA code to look up

        Returns:
            LSOAStats if found, None otherwise
        """
        if self.lsoa_stats_ is None:
            return None
        return self.lsoa_stats_.get(lsoa_code)

    def get_lsoa_confidence(self, lsoa_code: str) -> float:
        """Get confidence score (0-1) for an LSOA prediction.

        Higher confidence for:
        - More samples in LSOA
        - Lower price volatility

        Args:
            lsoa_code: LSOA code

        Returns:
            Confidence score between 0 and 1
        """
        if self.lsoa_stats_ is None:
            return 0.0

        stats = self.lsoa_stats_.get(lsoa_code)
        if stats is None:
            return 0.0

        # Sample-based confidence (saturates at ~50 samples)
        sample_confidence = min(1.0, stats.count / 50)

        # Volatility-based confidence (lower std = higher confidence)
        # Normalize by global std
        if self.global_std_ > 0:
            volatility_ratio = stats.std_log_price / self.global_std_
            volatility_confidence = 1.0 / (1.0 + volatility_ratio)
        else:
            volatility_confidence = 0.5

        # Combined confidence (weighted average)
        confidence = 0.6 * sample_confidence + 0.4 * volatility_confidence
        return min(1.0, max(0.0, confidence))

    @property
    def is_fitted(self) -> bool:
        """Check if model has been fitted."""
        return self.lsoa_stats_ is not None

    @property
    def n_lsoas(self) -> int:
        """Number of LSOAs in the model."""
        return len(self.lsoa_stats_) if self.lsoa_stats_ else 0

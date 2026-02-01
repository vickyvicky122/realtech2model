"""Tests for XGBoost wrapper module."""

import numpy as np
import pandas as pd
import pytest

from src.models.xgboost_wrapper import (
    DEFAULT_FEATURE_COLUMNS,
    XGBoostConfig,
    XGBoostWrapper,
)


@pytest.fixture
def sample_df():
    """Create sample training DataFrame."""
    np.random.seed(42)
    n_samples = 100

    df = pd.DataFrame({
        "property_type_D": np.random.randint(0, 2, n_samples),
        "property_type_S": np.random.randint(0, 2, n_samples),
        "property_type_T": np.random.randint(0, 2, n_samples),
        "property_type_F": np.random.randint(0, 2, n_samples),
        "property_type_O": np.random.randint(0, 2, n_samples),
        "is_freehold": np.random.randint(0, 2, n_samples),
        "is_new_build": np.random.randint(0, 2, n_samples),
        "year": np.random.randint(2020, 2024, n_samples),
        "month": np.random.randint(1, 13, n_samples),
        "quarter": np.random.randint(1, 5, n_samples),
        "day_of_week": np.random.randint(0, 7, n_samples),
        "is_weekend": np.random.randint(0, 2, n_samples),
        "days_since_2000": np.random.randint(7000, 9000, n_samples),
        "lsoa_median_price": np.random.uniform(200000, 800000, n_samples),
        "lsoa_mean_price": np.random.uniform(200000, 800000, n_samples),
        "lsoa_transaction_count": np.random.randint(1, 100, n_samples),
        "lsoa_price_std": np.random.uniform(10000, 100000, n_samples),
        "price_vs_lsoa_median": np.random.uniform(0.5, 1.5, n_samples),
        "district_median_price": np.random.uniform(200000, 800000, n_samples),
        "district_transaction_count": np.random.randint(10, 500, n_samples),
        "district_encoded": np.random.randint(0, 30, n_samples),
    })

    # Target: log price based on features
    base_price = 300000 + df["lsoa_median_price"] * 0.3
    noise = np.random.normal(0, 50000, n_samples)
    df["price"] = base_price + noise
    df["log_price"] = np.log1p(df["price"])

    return df


class TestXGBoostConfig:
    """Tests for XGBoostConfig."""

    def test_default_values(self):
        """Should have sensible defaults."""
        config = XGBoostConfig()

        assert config.n_estimators == 500
        assert config.max_depth == 6
        assert config.learning_rate == 0.05

    def test_to_dict(self):
        """Should convert to dictionary."""
        config = XGBoostConfig()
        d = config.to_dict()

        assert "n_estimators" in d
        assert "max_depth" in d
        assert isinstance(d, dict)


class TestXGBoostWrapper:
    """Tests for XGBoostWrapper."""

    def test_not_fitted_initially(self):
        """Model should not be fitted before fit() is called."""
        model = XGBoostWrapper()

        assert not model.is_fitted
        assert model.model_ is None

    def test_fit_creates_model(self, sample_df):
        """Fit should create the underlying model."""
        model = XGBoostWrapper()
        model.fit(sample_df)

        assert model.is_fitted
        assert model.model_ is not None

    def test_fit_returns_self(self, sample_df):
        """Fit should return self for chaining."""
        model = XGBoostWrapper()
        result = model.fit(sample_df)

        assert result is model

    def test_predict_returns_array(self, sample_df):
        """Predict should return numpy array."""
        model = XGBoostWrapper()
        model.fit(sample_df)

        predictions = model.predict(sample_df)

        assert isinstance(predictions, np.ndarray)
        assert len(predictions) == len(sample_df)

    def test_predict_before_fit_raises(self, sample_df):
        """Predict before fit should raise error."""
        model = XGBoostWrapper()

        with pytest.raises(ValueError, match="Model not fitted"):
            model.predict(sample_df)

    def test_predict_price_returns_original_scale(self, sample_df):
        """predict_price should return values in original price scale."""
        model = XGBoostWrapper()
        model.fit(sample_df)

        prices = model.predict_price(sample_df)

        # Prices should be positive and in reasonable range
        assert all(prices > 0)
        assert all(prices < 10_000_000)  # Less than 10 million

    def test_feature_importances_set_after_fit(self, sample_df):
        """Feature importances should be available after fit."""
        model = XGBoostWrapper()
        model.fit(sample_df)

        assert model.feature_importances_ is not None
        assert len(model.feature_importances_) == len(model.feature_columns)

    def test_get_top_features(self, sample_df):
        """Should return top features by importance."""
        model = XGBoostWrapper()
        model.fit(sample_df)

        top_5 = model.get_top_features(5)

        assert len(top_5) == 5
        assert all(isinstance(t, tuple) for t in top_5)
        # Should be sorted descending
        importances = [t[1] for t in top_5]
        assert importances == sorted(importances, reverse=True)

    def test_missing_feature_raises(self, sample_df):
        """Missing feature should raise error."""
        model = XGBoostWrapper()
        model.fit(sample_df)

        # Remove a feature
        partial_df = sample_df.drop(columns=["is_freehold"])

        with pytest.raises(ValueError, match="Missing feature columns"):
            model.predict(partial_df)

    def test_custom_config(self, sample_df):
        """Should use custom config."""
        config = XGBoostConfig(n_estimators=10, max_depth=3)
        model = XGBoostWrapper(config=config)
        model.fit(sample_df)

        assert model.config.n_estimators == 10
        assert model.config.max_depth == 3

    def test_custom_feature_columns(self):
        """Should accept custom feature columns."""
        custom_features = ["year", "month", "lsoa_median_price"]
        model = XGBoostWrapper(feature_columns=custom_features)

        assert model.feature_columns == custom_features

    def test_default_feature_columns(self):
        """Should use default feature columns."""
        model = XGBoostWrapper()

        assert model.feature_columns == DEFAULT_FEATURE_COLUMNS

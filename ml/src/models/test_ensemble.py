"""Tests for ensemble model."""

import numpy as np
import pandas as pd
import pytest

# Try to import xgboost - skip entire module if not available
try:
    import xgboost
    from src.models.ensemble import EnsembleModel, PredictionResult, _validate_loaded_model
    XGBOOST_AVAILABLE = True
except Exception:
    XGBOOST_AVAILABLE = False
    # Create dummy classes for type hints
    EnsembleModel = None
    PredictionResult = None
    _validate_loaded_model = None


@pytest.fixture
def sample_df():
    """Create sample DataFrame for testing."""
    np.random.seed(42)
    n_samples = 100

    return pd.DataFrame({
        "lsoa_code": [f"E0100000{i % 10}" for i in range(n_samples)],
        "price": np.random.randint(200000, 600000, n_samples),
        "log_price": np.log1p(np.random.randint(200000, 600000, n_samples)),
        "property_type_encoded": np.random.randint(0, 4, n_samples),
        "bedrooms": np.random.randint(1, 5, n_samples),
        "new_build": np.random.randint(0, 2, n_samples),
        "year": np.random.randint(2020, 2025, n_samples),
        "lsoa_median_price": np.random.randint(300000, 500000, n_samples),
        "district_encoded": np.random.randint(0, 10, n_samples),
    })


@pytest.mark.skipif(not XGBOOST_AVAILABLE, reason="XGBoost not available")
class TestEnsembleModel:
    """Tests for EnsembleModel class."""

    def test_default_weights(self):
        """Should initialize with default weights."""
        model = EnsembleModel()

        assert model.xgb_weight == 0.7
        assert model.spatial_weight == 0.3

    def test_normalizes_weights(self):
        """Should normalize weights to sum to 1."""
        model = EnsembleModel(xgb_weight=0.8, spatial_weight=0.4)

        assert np.isclose(model.xgb_weight + model.spatial_weight, 1.0)

    def test_auto_generates_version(self):
        """Should auto-generate version if not provided."""
        model = EnsembleModel()

        assert model.version.startswith("v1_")
        assert len(model.version) == 11  # v1_YYYYMMDD

    def test_not_fitted_initially(self):
        """Should not be fitted initially."""
        model = EnsembleModel()

        assert not model.is_fitted

    def test_predict_raises_if_not_fitted(self, sample_df):
        """Should raise error if predicting before fitting."""
        model = EnsembleModel()

        with pytest.raises(ValueError, match="not fitted"):
            model.predict(sample_df)


@pytest.mark.skipif(not XGBOOST_AVAILABLE, reason="XGBoost not available")
class TestValidateLoadedModel:
    """Tests for _validate_loaded_model function."""

    def test_rejects_missing_version(self):
        """Should reject model without version."""
        with pytest.raises(ValueError, match="version"):
            _validate_loaded_model({
                "xgb_weight": 0.7,
                "spatial_weight": 0.3,
                "xgboost": MockModel(),
                "spatial": MockModel(),
            })

    def test_rejects_invalid_weights(self):
        """Should reject model with invalid weights."""
        with pytest.raises(ValueError, match="weights"):
            _validate_loaded_model({
                "version": "v1_20240101",
                "xgb_weight": "invalid",
                "spatial_weight": 0.3,
                "xgboost": MockModel(),
                "spatial": MockModel(),
            })

    def test_rejects_invalid_xgboost(self):
        """Should reject model without valid xgboost."""
        with pytest.raises(ValueError, match="XGBoost"):
            _validate_loaded_model({
                "version": "v1_20240101",
                "xgb_weight": 0.7,
                "spatial_weight": 0.3,
                "xgboost": "not a model",
                "spatial": MockModel(),
            })

    def test_rejects_invalid_spatial(self):
        """Should reject model without valid spatial."""
        with pytest.raises(ValueError, match="spatial"):
            _validate_loaded_model({
                "version": "v1_20240101",
                "xgb_weight": 0.7,
                "spatial_weight": 0.3,
                "xgboost": MockModel(),
                "spatial": "not a model",
            })

    def test_accepts_valid_model(self):
        """Should accept valid model structure."""
        # Should not raise
        _validate_loaded_model({
            "version": "v1_20240101",
            "xgb_weight": 0.7,
            "spatial_weight": 0.3,
            "xgboost": MockModel(),
            "spatial": MockModel(),
        })


@pytest.mark.skipif(not XGBOOST_AVAILABLE, reason="XGBoost not available")
class TestEnsembleModelSaveLoad:
    """Tests for save/load functionality."""

    def test_load_raises_for_missing_file(self, tmp_path):
        """Should raise FileNotFoundError for missing file."""
        with pytest.raises(FileNotFoundError):
            EnsembleModel.load(tmp_path / "nonexistent.pkl")

    def test_load_raises_for_invalid_file(self, tmp_path):
        """Should raise ValueError for invalid file."""
        invalid_path = tmp_path / "invalid.pkl"
        invalid_path.write_text("not a pickle file")

        with pytest.raises(ValueError, match="Failed to load"):
            EnsembleModel.load(invalid_path)


class MockModel:
    """Mock model for testing validation."""

    def predict(self, X):
        return np.zeros(len(X))

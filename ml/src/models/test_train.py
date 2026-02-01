"""Tests for model training pipeline."""

import numpy as np
import pandas as pd
import pytest

# Try to import xgboost - skip entire module if not available
try:
    import xgboost
    from src.models.train import (
        TrainingReport,
        _split_data,
        _evaluate_model,
        load_trained_model,
    )
    XGBOOST_AVAILABLE = True
except Exception:
    XGBOOST_AVAILABLE = False
    TrainingReport = None
    _split_data = None
    _evaluate_model = None
    load_trained_model = None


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
        "year": [[2020, 2021, 2022, 2023, 2024][i % 5] for i in range(n_samples)],
        "lsoa_median_price": np.random.randint(300000, 500000, n_samples),
        "district_encoded": np.random.randint(0, 10, n_samples),
    })


@pytest.mark.skipif(not XGBOOST_AVAILABLE, reason="XGBoost not available")
class TestTrainingReport:
    """Tests for TrainingReport dataclass."""

    def test_default_values(self):
        """Should have sensible defaults."""
        report = TrainingReport()

        assert report.version == ""
        assert report.input_records == 0
        assert report.train_mae == 0.0
        assert report.n_susceptible == 0

    def test_to_dict(self):
        """Should convert to dictionary."""
        report = TrainingReport(
            version="v1_test",
            input_records=100,
            train_mae=0.05,
        )

        result = report.to_dict()

        assert result["version"] == "v1_test"
        assert result["input_records"] == 100
        assert result["train_mae"] == 0.05

    def test_log_summary_does_not_raise(self):
        """Should log summary without errors."""
        report = TrainingReport(
            version="v1_test",
            train_mae=0.05,
            eval_mae=0.06,
        )

        # Should not raise
        report.log_summary()


@pytest.mark.skipif(not XGBOOST_AVAILABLE, reason="XGBoost not available")
class TestSplitData:
    """Tests for _split_data function."""

    def test_random_split_without_date(self):
        """Should do random split when no date column."""
        df = pd.DataFrame({
            "price": range(100),
            "feature1": range(100),
        })

        train, eval_ = _split_data(df, eval_split=0.2, random_state=42)

        assert len(train) == 80
        assert len(eval_) == 20

    def test_temporal_split_with_year(self, sample_df):
        """Should do temporal split when year column exists."""
        train, eval_ = _split_data(sample_df, eval_split=0.2, random_state=42)

        # Most recent year (2024) should be in eval
        if "year" in train.columns:
            assert train["year"].max() < sample_df["year"].max()

    def test_preserves_all_rows(self, sample_df):
        """Should preserve all rows after split."""
        train, eval_ = _split_data(sample_df, eval_split=0.2, random_state=42)

        assert len(train) + len(eval_) == len(sample_df)


@pytest.mark.skipif(not XGBOOST_AVAILABLE, reason="XGBoost not available")
class TestEvaluateModel:
    """Tests for _evaluate_model function."""

    def test_returns_metrics_dict(self, sample_df):
        """Should return dict with standard metrics."""
        # Create mock model that returns reasonable predictions
        mock_model = MockEnsembleModel(sample_df["log_price"].mean())

        metrics = _evaluate_model(mock_model, sample_df)

        assert "mae" in metrics
        assert "rmse" in metrics
        assert "r2" in metrics
        assert "n_samples" in metrics

    def test_n_samples_correct(self, sample_df):
        """Should return correct sample count."""
        mock_model = MockEnsembleModel(sample_df["log_price"].mean())

        metrics = _evaluate_model(mock_model, sample_df)

        assert metrics["n_samples"] == len(sample_df)


@pytest.mark.skipif(not XGBOOST_AVAILABLE, reason="XGBoost not available")
class TestLoadTrainedModel:
    """Tests for load_trained_model function."""

    def test_raises_for_missing_file(self, tmp_path):
        """Should raise FileNotFoundError for missing file."""
        with pytest.raises(FileNotFoundError):
            load_trained_model(tmp_path / "nonexistent.pkl")

    def test_raises_for_invalid_file(self, tmp_path):
        """Should raise ValueError for invalid file."""
        invalid_path = tmp_path / "invalid.pkl"
        invalid_path.write_text("not a model")

        with pytest.raises(ValueError):
            load_trained_model(invalid_path)


class MockEnsembleModel:
    """Mock ensemble model for testing."""

    def __init__(self, constant_value: float = 12.5):
        self.constant_value = constant_value

    def predict(self, df: pd.DataFrame) -> np.ndarray:
        return np.full(len(df), self.constant_value)

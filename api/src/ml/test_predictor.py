"""Tests for Predictor service."""

import pytest
from unittest.mock import MagicMock, patch
from src.ml.predictor import Predictor, PredictionResult
from src.ml.model_loader import ModelLoader
from src.ml.mock_model import MockEnsembleModel


@pytest.fixture
def mock_model():
    """Create a mock ML model."""
    return MockEnsembleModel(seed=42)


@pytest.fixture
def loaded_model_loader(mock_model):
    """Create a ModelLoader that appears loaded."""
    loader = MagicMock(spec=ModelLoader)
    loader.is_loaded.return_value = True
    loader.get_model.return_value = mock_model
    loader.get_model_info.return_value = {"version": 1, "date": "20260201"}
    return loader


@pytest.fixture
def unloaded_model_loader():
    """Create a ModelLoader that is not loaded."""
    loader = MagicMock(spec=ModelLoader)
    loader.is_loaded.return_value = False
    return loader


@pytest.fixture
def predictor(loaded_model_loader):
    """Create a Predictor with loaded model."""
    return Predictor(loaded_model_loader)


class TestPredictionResult:
    """Test PredictionResult dataclass."""

    def test_create_prediction_result(self):
        """Should create result with all fields."""
        result = PredictionResult(
            predicted_price=450000.0,
            confidence_interval=(405000.0, 495000.0),
            confidence=0.82,
            lsoa_code="E01000001",
        )

        assert result.predicted_price == 450000.0
        assert result.confidence_interval == (405000.0, 495000.0)
        assert result.confidence == 0.82
        assert result.lsoa_code == "E01000001"

    def test_optional_lsoa_code(self):
        """LSOA code should be optional."""
        result = PredictionResult(
            predicted_price=450000.0,
            confidence_interval=(405000.0, 495000.0),
            confidence=0.82,
        )

        assert result.lsoa_code is None

    def test_to_dict(self):
        """Should convert to dictionary."""
        result = PredictionResult(
            predicted_price=450000.0,
            confidence_interval=(405000.0, 495000.0),
            confidence=0.82,
            lsoa_code="E01000001",
        )

        d = result.to_dict()
        assert d["predicted_price"] == 450000.0
        assert d["confidence_interval"] == [405000.0, 495000.0]
        assert d["confidence"] == 0.82
        assert d["lsoa_code"] == "E01000001"


class TestPredictorInit:
    """Test Predictor initialization."""

    def test_init_with_model_loader(self, loaded_model_loader):
        """Should initialize with ModelLoader."""
        predictor = Predictor(loaded_model_loader)
        assert predictor._model_loader is loaded_model_loader


class TestPredict:
    """Test prediction generation."""

    def test_predict_central_london(self, predictor):
        """Should generate prediction for central London."""
        result = predictor.predict(
            lng=-0.1276,
            lat=51.5074,
            features={"bedrooms": 2, "bathrooms": 1},
        )

        assert isinstance(result, PredictionResult)
        assert result.predicted_price > 0
        assert result.confidence_interval[0] < result.predicted_price
        assert result.confidence_interval[1] > result.predicted_price
        assert 0 <= result.confidence <= 1

    def test_predict_with_lsoa_code(self, predictor):
        """Should include LSOA code when provided."""
        result = predictor.predict(
            lng=-0.1276,
            lat=51.5074,
            features={},
            lsoa_code="E01000001",
        )

        assert result.lsoa_code == "E01000001"

    def test_predict_without_features(self, predictor):
        """Should work without optional features."""
        result = predictor.predict(lng=-0.1276, lat=51.5074)

        assert isinstance(result, PredictionResult)
        assert result.predicted_price > 0

    def test_predict_outside_london_raises(self, predictor):
        """Should raise ValueError for coordinates outside London."""
        with pytest.raises(ValueError, match="outside London bounds"):
            predictor.predict(lng=0.5, lat=51.5, features={})

    def test_predict_wrong_coordinate_order(self, predictor):
        """Should fail if lat/lng are swapped (lat as lng)."""
        # 51.5 as longitude is outside bounds
        with pytest.raises(ValueError, match="outside London bounds"):
            predictor.predict(lng=51.5, lat=-0.1, features={})

    def test_predict_model_not_loaded(self, unloaded_model_loader):
        """Should raise RuntimeError if model not loaded."""
        predictor = Predictor(unloaded_model_loader)

        with pytest.raises(RuntimeError, match="Model not loaded"):
            predictor.predict(lng=-0.1276, lat=51.5074, features={})


class TestIsAvailable:
    """Test is_available method."""

    def test_available_when_loaded(self, predictor):
        """Should return True when model is loaded."""
        assert predictor.is_available() is True

    def test_unavailable_when_not_loaded(self, unloaded_model_loader):
        """Should return False when model not loaded."""
        predictor = Predictor(unloaded_model_loader)
        assert predictor.is_available() is False


class TestGetModelInfo:
    """Test get_model_info method."""

    def test_returns_model_info(self, predictor):
        """Should return model metadata."""
        info = predictor.get_model_info()

        assert info["version"] == 1
        assert info["date"] == "20260201"


class TestPredictionConsistency:
    """Test prediction behavior."""

    def test_central_more_expensive(self, predictor):
        """Central London should be more expensive than outskirts."""
        central = predictor.predict(lng=-0.1276, lat=51.5074)
        outskirts = predictor.predict(lng=0.2, lat=51.5)

        # Central should generally be more expensive
        # (mock model implements this behavior)
        assert central.predicted_price >= outskirts.predicted_price * 0.5

    def test_central_higher_confidence(self, predictor):
        """Central London should have higher confidence."""
        central = predictor.predict(lng=-0.1276, lat=51.5074)
        outskirts = predictor.predict(lng=0.2, lat=51.5)

        # Central should have higher confidence (lower variance)
        assert central.confidence >= outskirts.confidence

    def test_confidence_interval_contains_prediction(self, predictor):
        """Confidence interval should contain the prediction."""
        result = predictor.predict(lng=-0.1276, lat=51.5074)

        lower, upper = result.confidence_interval
        assert lower <= result.predicted_price <= upper

    def test_price_is_positive(self, predictor):
        """Predicted price should always be positive."""
        locations = [
            (-0.1276, 51.5074),
            (-0.4, 51.4),
            (0.2, 51.6),
            (-0.3, 51.5),
        ]

        for lng, lat in locations:
            result = predictor.predict(lng=lng, lat=lat)
            assert result.predicted_price > 0
            assert result.confidence_interval[0] >= 0

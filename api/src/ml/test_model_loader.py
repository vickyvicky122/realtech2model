"""Tests for ModelLoader."""

import pickle
import pytest
from pathlib import Path
from unittest.mock import patch, mock_open
from src.ml.model_loader import ModelLoader
from src.ml.mock_model import MockEnsembleModel


@pytest.fixture
def temp_models_dir(tmp_path):
    """Create a temporary models directory."""
    models_dir = tmp_path / "models"
    models_dir.mkdir()
    return models_dir


@pytest.fixture
def model_loader(temp_models_dir):
    """Create a ModelLoader with temporary directory."""
    return ModelLoader(models_dir=str(temp_models_dir))


@pytest.fixture
def create_test_model(temp_models_dir):
    """Factory to create test model files."""
    def _create(version: int = 1, date: str = "20260201"):
        filename = f"ensemble_v{version}_{date}.pkl"
        filepath = temp_models_dir / filename
        model = MockEnsembleModel(seed=42)
        with open(filepath, "wb") as f:
            pickle.dump(model, f)
        return filepath
    return _create


class TestModelLoaderInit:
    """Test ModelLoader initialization."""

    def test_init_with_default_path(self):
        """Should initialize with default models directory."""
        loader = ModelLoader()
        assert loader._models_dir == Path("api/data/models")

    def test_init_with_custom_path(self, temp_models_dir):
        """Should initialize with custom models directory."""
        loader = ModelLoader(models_dir=str(temp_models_dir))
        assert loader._models_dir == temp_models_dir

    def test_init_model_not_loaded(self, model_loader):
        """Model should not be loaded initially."""
        assert model_loader.is_loaded() is False
        assert model_loader._model is None


class TestLoadLatestModel:
    """Test loading the latest model."""

    def test_load_single_model(self, model_loader, create_test_model):
        """Should load when single model file exists."""
        create_test_model(version=1, date="20260201")
        result = model_loader.load_latest_model()
        assert result is True
        assert model_loader.is_loaded() is True

    def test_load_latest_version(self, model_loader, create_test_model):
        """Should load highest version when multiple exist."""
        create_test_model(version=1, date="20260101")
        create_test_model(version=2, date="20260201")
        create_test_model(version=1, date="20260301")

        model_loader.load_latest_model()
        info = model_loader.get_model_info()

        # Should load v2 (highest version)
        assert info["version"] == 2

    def test_load_latest_date_same_version(self, model_loader, create_test_model):
        """Should load newest date when versions are equal."""
        create_test_model(version=1, date="20260101")
        create_test_model(version=1, date="20260201")
        create_test_model(version=1, date="20260115")

        model_loader.load_latest_model()
        info = model_loader.get_model_info()

        # Should load the latest date
        assert info["date"] == "20260201"

    def test_load_no_model_files(self, model_loader):
        """Should return False when no model files exist."""
        result = model_loader.load_latest_model()
        assert result is False
        assert model_loader.is_loaded() is False

    def test_load_invalid_pickle(self, model_loader, temp_models_dir):
        """Should handle corrupted pickle files gracefully."""
        # Create invalid pickle file
        filepath = temp_models_dir / "ensemble_v1_20260201.pkl"
        filepath.write_text("not a valid pickle")

        result = model_loader.load_latest_model()
        assert result is False
        assert model_loader.is_loaded() is False


class TestGetModel:
    """Test getting the loaded model."""

    def test_get_model_when_loaded(self, model_loader, create_test_model):
        """Should return model when loaded."""
        create_test_model()
        model_loader.load_latest_model()

        model = model_loader.get_model()
        assert model is not None
        assert hasattr(model, "predict")
        assert hasattr(model, "predict_variance")

    def test_get_model_when_not_loaded(self, model_loader):
        """Should raise RuntimeError when not loaded."""
        with pytest.raises(RuntimeError, match="Model not loaded"):
            model_loader.get_model()


class TestGetModelInfo:
    """Test getting model metadata."""

    def test_model_info_when_loaded(self, model_loader, create_test_model):
        """Should return model metadata."""
        create_test_model(version=2, date="20260315")
        model_loader.load_latest_model()

        info = model_loader.get_model_info()
        assert info["version"] == 2
        assert info["date"] == "20260315"
        assert "ensemble_v2_20260315.pkl" in info["filename"]

    def test_model_info_when_not_loaded(self, model_loader):
        """Should return empty dict when not loaded."""
        info = model_loader.get_model_info()
        assert info == {}


class TestIsLoaded:
    """Test is_loaded method."""

    def test_is_loaded_false_initially(self, model_loader):
        """Should be False before loading."""
        assert model_loader.is_loaded() is False

    def test_is_loaded_true_after_load(self, model_loader, create_test_model):
        """Should be True after successful load."""
        create_test_model()
        model_loader.load_latest_model()
        assert model_loader.is_loaded() is True

    def test_is_loaded_false_after_unload(self, model_loader, create_test_model):
        """Should be False after unload."""
        create_test_model()
        model_loader.load_latest_model()
        model_loader.unload()
        assert model_loader.is_loaded() is False


class TestUnload:
    """Test unloading the model."""

    def test_unload_clears_model(self, model_loader, create_test_model):
        """Should clear model and info."""
        create_test_model()
        model_loader.load_latest_model()

        model_loader.unload()

        assert model_loader._model is None
        assert model_loader._model_info == {}

    def test_unload_when_not_loaded(self, model_loader):
        """Should handle unload when nothing loaded."""
        model_loader.unload()  # Should not raise
        assert model_loader.is_loaded() is False


class TestVersionParsing:
    """Test filename version parsing."""

    def test_parse_valid_filename(self, model_loader, temp_models_dir):
        """Should parse version and date from valid filename."""
        filepath = str(temp_models_dir / "ensemble_v3_20260415.pkl")
        version, date = model_loader._parse_version_key(filepath)
        assert version == 3
        assert date == "20260415"

    def test_parse_invalid_filename(self, model_loader):
        """Should raise ValueError for invalid filename."""
        with pytest.raises(ValueError, match="doesn't match pattern"):
            model_loader._parse_version_key("invalid_model.pkl")

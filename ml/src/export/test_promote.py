"""Tests for model promotion module."""

import pandas as pd
import pytest
import joblib

from src.export.promote import (
    get_latest_file,
    archive_old_files,
    promote_model,
    promote_predictions,
    verify_deployment,
    PromotionResult,
)


class TestGetLatestFile:
    """Tests for get_latest_file function."""

    def test_returns_latest(self, tmp_path):
        """Should return most recently modified file."""
        import time

        (tmp_path / "old.txt").write_text("old")
        time.sleep(0.1)
        (tmp_path / "new.txt").write_text("new")

        result = get_latest_file(tmp_path, "*.txt")

        assert result.name == "new.txt"

    def test_returns_none_for_no_matches(self, tmp_path):
        """Should return None if no matches."""
        result = get_latest_file(tmp_path, "*.xyz")

        assert result is None


class TestArchiveOldFiles:
    """Tests for archive_old_files function."""

    def test_archives_files(self, tmp_path):
        """Should move files to archive directory."""
        prod_dir = tmp_path / "prod"
        archive_dir = tmp_path / "archive"
        prod_dir.mkdir()

        (prod_dir / "model.pkl").write_text("data")

        archived = archive_old_files(prod_dir, archive_dir)

        assert len(archived) == 1
        assert not (prod_dir / "model.pkl").exists()
        assert archive_dir.exists()

    def test_keeps_latest(self, tmp_path):
        """Should keep latest N files."""
        import time

        prod_dir = tmp_path / "prod"
        archive_dir = tmp_path / "archive"
        prod_dir.mkdir()

        (prod_dir / "old.pkl").write_text("old")
        time.sleep(0.1)
        (prod_dir / "new.pkl").write_text("new")

        archived = archive_old_files(prod_dir, archive_dir, "*.pkl", keep_latest=1)

        assert len(archived) == 1
        assert (prod_dir / "new.pkl").exists()
        assert not (prod_dir / "old.pkl").exists()

    def test_skips_gitkeep(self, tmp_path):
        """Should skip .gitkeep files."""
        prod_dir = tmp_path / "prod"
        archive_dir = tmp_path / "archive"
        prod_dir.mkdir()

        (prod_dir / ".gitkeep").write_text("")
        (prod_dir / "model.pkl").write_text("data")

        archived = archive_old_files(prod_dir, archive_dir)

        assert len(archived) == 1
        assert (prod_dir / ".gitkeep").exists()


class TestPromoteModel:
    """Tests for promote_model function."""

    def test_promotes_valid_model(self, tmp_path):
        """Should promote valid model file."""
        source = tmp_path / "source"
        api_dir = tmp_path / "api" / "models"
        source.mkdir()

        # Create mock model file
        model_data = {
            "version": "v1_test",
            "xgboost": MockModel(),
            "spatial": MockModel(),
            "xgb_weight": 0.7,
            "spatial_weight": 0.3,
        }
        model_path = source / "model.pkl"
        joblib.dump(model_data, model_path)

        result = promote_model(model_path, api_dir)

        assert result.success
        assert (api_dir / "model.pkl").exists()

    def test_fails_for_missing_source(self, tmp_path):
        """Should fail for missing source file."""
        api_dir = tmp_path / "api" / "models"

        result = promote_model(tmp_path / "nonexistent.pkl", api_dir)

        assert not result.success
        assert "not found" in result.error

    def test_fails_for_invalid_model(self, tmp_path):
        """Should fail for invalid model format."""
        source = tmp_path / "source"
        api_dir = tmp_path / "api" / "models"
        source.mkdir()

        # Create invalid model file
        model_path = source / "model.pkl"
        joblib.dump({"wrong": "format"}, model_path)

        result = promote_model(model_path, api_dir)

        assert not result.success
        assert "validation failed" in result.error.lower()


class TestPromotePredictions:
    """Tests for promote_predictions function."""

    def test_promotes_valid_predictions(self, tmp_path):
        """Should promote valid predictions file."""
        source = tmp_path / "source"
        api_dir = tmp_path / "api" / "predictions"
        source.mkdir()

        # Create mock predictions
        df = pd.DataFrame({
            "lsoa_code": [f"E0100000{i}" for i in range(200)],
            "predicted_price": [400000] * 200,
            "confidence": [0.8] * 200,
            "signal": ["BUY"] * 200,
        })
        pred_path = source / "predictions.parquet"
        df.to_parquet(pred_path)

        result = promote_predictions(pred_path, api_dir)

        assert result.success
        assert (api_dir / "predictions.parquet").exists()

    def test_fails_for_missing_columns(self, tmp_path):
        """Should fail for missing required columns."""
        source = tmp_path / "source"
        api_dir = tmp_path / "api" / "predictions"
        source.mkdir()

        # Create predictions missing required columns
        df = pd.DataFrame({
            "lsoa_code": ["E01000001"],
            "some_column": [123],
        })
        pred_path = source / "predictions.parquet"
        df.to_parquet(pred_path)

        result = promote_predictions(pred_path, api_dir)

        assert not result.success
        assert "Missing columns" in result.error

    def test_fails_for_too_few_predictions(self, tmp_path):
        """Should fail for too few predictions."""
        source = tmp_path / "source"
        api_dir = tmp_path / "api" / "predictions"
        source.mkdir()

        # Create valid but small predictions
        df = pd.DataFrame({
            "lsoa_code": ["E01000001"],
            "predicted_price": [400000],
            "confidence": [0.8],
            "signal": ["BUY"],
        })
        pred_path = source / "predictions.parquet"
        df.to_parquet(pred_path)

        result = promote_predictions(pred_path, api_dir)

        assert not result.success
        assert "Too few" in result.error


class TestVerifyDeployment:
    """Tests for verify_deployment function."""

    def test_not_ready_without_files(self, tmp_path):
        """Should report not ready when files missing."""
        api_dir = tmp_path / "api"
        (api_dir / "models").mkdir(parents=True)
        (api_dir / "predictions").mkdir(parents=True)

        result = verify_deployment(api_dir)

        assert not result["ready"]
        assert result["model_file"] is None
        assert result["predictions_file"] is None

    def test_ready_with_files(self, tmp_path):
        """Should report ready when files present."""
        api_dir = tmp_path / "api"
        models_dir = api_dir / "models"
        predictions_dir = api_dir / "predictions"
        models_dir.mkdir(parents=True)
        predictions_dir.mkdir(parents=True)

        # Create model file
        model_data = {"test": "data", "xgboost": MockModel(), "spatial": MockModel()}
        joblib.dump(model_data, models_dir / "model.pkl")

        # Create predictions file
        df = pd.DataFrame({
            "lsoa_code": [f"E0100000{i}" for i in range(200)],
            "predicted_price": [400000] * 200,
            "confidence": [0.8] * 200,
            "signal": ["BUY"] * 200,
        })
        df.to_parquet(predictions_dir / "predictions.parquet")

        result = verify_deployment(api_dir)

        assert result["ready"]
        assert result["n_predictions"] == 200


class MockModel:
    """Mock model for testing."""

    def predict(self, X):
        return [0] * len(X)

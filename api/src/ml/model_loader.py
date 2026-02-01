"""Model loader for versioned ML model files.

Loads pickle/joblib model files following the naming convention:
ensemble_v{version}_{YYYYMMDD}.pkl
"""

import glob
import os
import pickle
import re
from pathlib import Path
from typing import Any, Optional
from loguru import logger

# Import model classes needed for unpickling
# These must be imported before pickle.load() is called
import src.models.xgboost_wrapper  # noqa: F401
import src.models.spatial_model  # noqa: F401
import src.models.ensemble  # noqa: F401

# Default models directory - configurable via MODELS_DIR env var
DEFAULT_MODELS_DIR = os.getenv("MODELS_DIR", "data/models")


class ModelLoader:
    """Loads and manages ML model lifecycle.

    Handles versioned pickle model files with automatic selection
    of the latest version based on filename patterns.
    """

    # Pattern for model filenames: ensemble_v{version}_{date}.pkl
    FILENAME_PATTERN = re.compile(r"ensemble_v(\d+)_(\d{8})\.pkl$")

    def __init__(self, models_dir: str | None = None) -> None:
        """Initialize the model loader.

        Args:
            models_dir: Directory containing model pickle files.
                       Defaults to MODELS_DIR env var or 'data/models'.
        """
        if models_dir is None:
            models_dir = DEFAULT_MODELS_DIR
        self._models_dir = Path(models_dir)
        self._model: Optional[Any] = None
        self._model_info: dict[str, Any] = {}

    def load_latest_model(self) -> bool:
        """Load the latest versioned model from disk.

        Searches for model files matching the pattern ensemble_v*_*.pkl
        and loads the one with the highest version and date.

        Returns:
            True if model loaded successfully, False otherwise.
        """
        pattern = str(self._models_dir / "ensemble_v*_*.pkl")
        model_files = glob.glob(pattern)

        if not model_files:
            logger.error(
                "No model files found",
                pattern=pattern,
                models_dir=str(self._models_dir),
            )
            return False

        # Sort by version and date to get latest
        try:
            latest = max(model_files, key=self._parse_version_key)
        except ValueError as e:
            logger.error(
                "Failed to parse model filenames",
                files=model_files,
                error=str(e),
            )
            return False

        return self._load_model_file(latest)

    def _load_model_file(self, path: str) -> bool:
        """Load a specific model file.

        Args:
            path: Path to the model pickle file.

        Returns:
            True if loaded successfully, False otherwise.
        """
        try:
            with open(path, "rb") as f:
                self._model = pickle.load(f)
            self._model_info = self._extract_model_info(path)
            logger.info(
                "Model loaded successfully",
                **self._model_info,
            )
            return True
        except FileNotFoundError:
            logger.error("Model file not found", path=path)
            return False
        except pickle.UnpicklingError as e:
            logger.error(
                "Failed to unpickle model",
                path=path,
                error=str(e),
            )
            return False
        except Exception as e:
            logger.error(
                "Unexpected error loading model",
                path=path,
                error=str(e),
                error_type=type(e).__name__,
            )
            return False

    def _parse_version_key(self, filepath: str) -> tuple[int, str]:
        """Parse version and date from filename for sorting.

        Args:
            filepath: Path to model file.

        Returns:
            Tuple of (version_number, date_string) for sorting.

        Raises:
            ValueError: If filename doesn't match expected pattern.
        """
        filename = Path(filepath).name
        match = self.FILENAME_PATTERN.search(filename)

        if not match:
            raise ValueError(f"Filename doesn't match pattern: {filename}")

        version = int(match.group(1))
        date = match.group(2)
        return (version, date)

    def _extract_model_info(self, filepath: str) -> dict[str, Any]:
        """Extract metadata from model filename.

        Args:
            filepath: Path to model file.

        Returns:
            Dictionary with version and date information.
        """
        filename = Path(filepath).name
        match = self.FILENAME_PATTERN.search(filename)

        if match:
            return {
                "version": int(match.group(1)),
                "date": match.group(2),
                "filename": filename,
                "path": filepath,
            }
        return {"filename": filename, "path": filepath}

    def is_loaded(self) -> bool:
        """Check if a model is currently loaded.

        Returns:
            True if model is loaded, False otherwise.
        """
        return self._model is not None

    def get_model(self) -> Any:
        """Get the loaded model instance.

        Returns:
            The loaded model object.

        Raises:
            RuntimeError: If no model is loaded.
        """
        if not self.is_loaded():
            raise RuntimeError("Model not loaded - call load_latest_model() first")
        return self._model

    def get_model_info(self) -> dict[str, Any]:
        """Get metadata about the loaded model.

        Returns:
            Dictionary with model version, date, and path information.
        """
        return self._model_info.copy()

    def unload(self) -> None:
        """Unload the current model from memory."""
        self._model = None
        self._model_info = {}
        logger.info("Model unloaded")

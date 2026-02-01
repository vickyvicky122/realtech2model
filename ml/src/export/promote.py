"""Model and prediction promotion to production.

Handles copying validated models/predictions to API data directories
and archiving old versions.
"""

import shutil
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from loguru import logger


@dataclass
class PromotionResult:
    """Result of a promotion operation."""

    success: bool
    source_path: str
    dest_path: str
    archived_path: str | None
    error: str | None = None


def get_latest_file(directory: Path, pattern: str) -> Path | None:
    """Get the most recently modified file matching pattern.

    Args:
        directory: Directory to search
        pattern: Glob pattern (e.g., "*.pkl", "*.parquet")

    Returns:
        Path to latest file, or None if no matches
    """
    files = list(directory.glob(pattern))
    if not files:
        return None
    return max(files, key=lambda p: p.stat().st_mtime)


def archive_old_files(
    production_dir: Path,
    archive_dir: Path,
    pattern: str = "*",
    keep_latest: int = 0,
) -> list[Path]:
    """Archive files from production directory.

    Moves files to archive with timestamp prefix.

    Args:
        production_dir: Directory containing production files
        archive_dir: Directory for archived files
        pattern: Glob pattern for files to archive
        keep_latest: Number of latest files to keep (0 = archive all)

    Returns:
        List of archived file paths
    """
    production_dir = Path(production_dir)
    archive_dir = Path(archive_dir)
    archive_dir.mkdir(parents=True, exist_ok=True)

    # Get files sorted by modification time (newest first)
    files = sorted(
        production_dir.glob(pattern),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )

    # Skip .gitkeep and other hidden files
    files = [f for f in files if not f.name.startswith(".")]

    # Keep the latest N files
    files_to_archive = files[keep_latest:] if keep_latest > 0 else files

    archived = []
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    for file_path in files_to_archive:
        archive_name = f"{timestamp}_{file_path.name}"
        archive_path = archive_dir / archive_name

        shutil.move(str(file_path), str(archive_path))
        archived.append(archive_path)
        logger.info(f"Archived {file_path.name} -> {archive_path}")

    return archived


def promote_model(
    source_path: Path | str,
    api_models_dir: Path | str,
    archive_dir: Path | str | None = None,
) -> PromotionResult:
    """Promote a model file to production.

    Args:
        source_path: Path to validated model file
        api_models_dir: API models directory (api/data/models/)
        archive_dir: Optional archive directory for old models

    Returns:
        PromotionResult with status
    """
    source_path = Path(source_path)
    api_models_dir = Path(api_models_dir)

    if not source_path.exists():
        return PromotionResult(
            success=False,
            source_path=str(source_path),
            dest_path="",
            archived_path=None,
            error=f"Source model not found: {source_path}",
        )

    # Validate model can be loaded
    try:
        import joblib
        model_data = joblib.load(source_path)
        if "xgboost" not in model_data or "spatial" not in model_data:
            raise ValueError("Invalid model format")
    except Exception as e:
        return PromotionResult(
            success=False,
            source_path=str(source_path),
            dest_path="",
            archived_path=None,
            error=f"Model validation failed: {e}",
        )

    # Archive old models if requested
    archived_path = None
    if archive_dir:
        archive_dir = Path(archive_dir)
        archived = archive_old_files(api_models_dir, archive_dir, "*.pkl")
        if archived:
            archived_path = str(archived[0])

    # Copy to production
    api_models_dir.mkdir(parents=True, exist_ok=True)
    dest_path = api_models_dir / source_path.name
    shutil.copy2(str(source_path), str(dest_path))

    logger.info(f"Promoted model: {source_path.name} -> {dest_path}")

    return PromotionResult(
        success=True,
        source_path=str(source_path),
        dest_path=str(dest_path),
        archived_path=archived_path,
    )


def promote_predictions(
    source_path: Path | str,
    api_predictions_dir: Path | str,
    archive_dir: Path | str | None = None,
) -> PromotionResult:
    """Promote predictions file to production.

    Args:
        source_path: Path to predictions Parquet file
        api_predictions_dir: API predictions directory (api/data/predictions/)
        archive_dir: Optional archive directory for old predictions

    Returns:
        PromotionResult with status
    """
    source_path = Path(source_path)
    api_predictions_dir = Path(api_predictions_dir)

    if not source_path.exists():
        return PromotionResult(
            success=False,
            source_path=str(source_path),
            dest_path="",
            archived_path=None,
            error=f"Source predictions not found: {source_path}",
        )

    # Validate predictions file
    try:
        import pandas as pd
        df = pd.read_parquet(source_path)
        required_cols = ["lsoa_code", "predicted_price", "confidence", "signal"]
        missing = [c for c in required_cols if c not in df.columns]
        if missing:
            raise ValueError(f"Missing columns: {missing}")
        if len(df) < 100:
            raise ValueError(f"Too few predictions: {len(df)}")
    except Exception as e:
        return PromotionResult(
            success=False,
            source_path=str(source_path),
            dest_path="",
            archived_path=None,
            error=f"Predictions validation failed: {e}",
        )

    # Archive old predictions if requested
    archived_path = None
    if archive_dir:
        archive_dir = Path(archive_dir)
        archived = archive_old_files(api_predictions_dir, archive_dir, "*.parquet")
        if archived:
            archived_path = str(archived[0])

    # Copy to production
    api_predictions_dir.mkdir(parents=True, exist_ok=True)
    dest_path = api_predictions_dir / source_path.name
    shutil.copy2(str(source_path), str(dest_path))

    logger.info(f"Promoted predictions: {source_path.name} -> {dest_path}")

    return PromotionResult(
        success=True,
        source_path=str(source_path),
        dest_path=str(dest_path),
        archived_path=archived_path,
    )


def verify_deployment(
    api_data_dir: Path | str,
) -> dict:
    """Verify deployment by checking production files.

    Args:
        api_data_dir: API data directory (api/data/)

    Returns:
        Dictionary with verification status
    """
    api_data_dir = Path(api_data_dir)

    # Check for model
    models_dir = api_data_dir / "models"
    model_file = get_latest_file(models_dir, "*.pkl")

    # Check for predictions
    predictions_dir = api_data_dir / "predictions"
    predictions_file = get_latest_file(predictions_dir, "*.parquet")

    result = {
        "models_dir_exists": models_dir.exists(),
        "predictions_dir_exists": predictions_dir.exists(),
        "model_file": str(model_file) if model_file else None,
        "predictions_file": str(predictions_file) if predictions_file else None,
        "ready": model_file is not None and predictions_file is not None,
    }

    if result["ready"]:
        # Get file info
        import pandas as pd
        df = pd.read_parquet(predictions_file)
        result["n_predictions"] = len(df)
        result["model_size_mb"] = round(model_file.stat().st_size / 1024 / 1024, 2)

    return result

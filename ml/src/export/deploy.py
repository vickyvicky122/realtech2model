"""Deployment pipeline orchestrator.

Coordinates the full deployment flow:
1. Load and validate model
2. Generate LSOA predictions
3. Export to Parquet
4. Promote to production
5. Archive old versions
6. Verify deployment
"""

import time
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

import pandas as pd
from loguru import logger

from src.export.predictions import generate_lsoa_predictions, export_to_parquet
from src.export.promote import (
    promote_model,
    promote_predictions,
    verify_deployment,
    PromotionResult,
)


@dataclass
class DeploymentResult:
    """Result of deployment pipeline."""

    success: bool
    version: str

    # Counts
    n_lsoas: int
    n_predictions: int

    # Paths
    model_path: str
    predictions_path: str
    api_model_path: str
    api_predictions_path: str

    # Promotion results
    model_promotion: PromotionResult | None
    predictions_promotion: PromotionResult | None

    # Errors
    errors: list[str] = field(default_factory=list)

    # Timing
    duration_seconds: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        return {
            "success": self.success,
            "version": self.version,
            "n_lsoas": self.n_lsoas,
            "n_predictions": self.n_predictions,
            "model_path": self.model_path,
            "predictions_path": self.predictions_path,
            "api_model_path": self.api_model_path,
            "api_predictions_path": self.api_predictions_path,
            "errors": self.errors,
            "duration_seconds": self.duration_seconds,
        }

    def log_summary(self) -> None:
        """Log deployment summary."""
        status = "SUCCESS" if self.success else "FAILED"
        logger.info(
            f"Deployment {status}",
            version=self.version,
            n_lsoas=self.n_lsoas,
            n_predictions=self.n_predictions,
            duration_s=round(self.duration_seconds, 2),
        )
        if self.errors:
            for error in self.errors:
                logger.error(f"  {error}")


def run_deployment_pipeline(
    model_path: Path | str,
    sir_path: Path | str,
    feature_path: Path | str,
    output_dir: Path | str,
    api_data_dir: Path | str,
    version: str | None = None,
    skip_validation: bool = False,
    archive_old: bool = True,
) -> DeploymentResult:
    """Run the complete deployment pipeline.

    Pipeline steps:
    1. Load trained model and SIR classifications
    2. Load feature data to get unique LSOAs
    3. Generate predictions for all LSOAs
    4. Export to Parquet with version tag
    5. Optionally validate model before promotion
    6. Promote model and predictions to API directories
    7. Archive old production files
    8. Verify deployment

    Args:
        model_path: Path to trained ensemble model
        sir_path: Path to SIR classifications Parquet
        feature_path: Path to feature Parquet
        output_dir: Directory for export output
        api_data_dir: API data directory (api/data/)
        version: Version tag (default: auto from model)
        skip_validation: Skip model validation step
        archive_old: Archive old production files

    Returns:
        DeploymentResult with status and paths
    """
    start_time = time.time()
    errors = []

    model_path = Path(model_path)
    sir_path = Path(sir_path)
    feature_path = Path(feature_path)
    output_dir = Path(output_dir)
    api_data_dir = Path(api_data_dir)

    logger.info(
        "Starting deployment pipeline",
        model=str(model_path),
        api_dir=str(api_data_dir),
    )

    # === Step 1: Load model ===
    logger.info("Step 1: Loading model")
    try:
        from src.models.ensemble import EnsembleModel
        model = EnsembleModel.load(model_path)
        if version is None:
            version = model.version
    except Exception as e:
        errors.append(f"Failed to load model: {e}")
        return DeploymentResult(
            success=False,
            version=version or "unknown",
            n_lsoas=0,
            n_predictions=0,
            model_path=str(model_path),
            predictions_path="",
            api_model_path="",
            api_predictions_path="",
            model_promotion=None,
            predictions_promotion=None,
            errors=errors,
            duration_seconds=time.time() - start_time,
        )

    # === Step 2: Load SIR and features ===
    logger.info("Step 2: Loading SIR and feature data")
    try:
        sir_df = pd.read_parquet(sir_path)
        feature_df = pd.read_parquet(feature_path)
    except Exception as e:
        errors.append(f"Failed to load data: {e}")
        return DeploymentResult(
            success=False,
            version=version,
            n_lsoas=0,
            n_predictions=0,
            model_path=str(model_path),
            predictions_path="",
            api_model_path="",
            api_predictions_path="",
            model_promotion=None,
            predictions_promotion=None,
            errors=errors,
            duration_seconds=time.time() - start_time,
        )

    n_lsoas = feature_df["lsoa_code"].nunique()

    # === Step 3: Generate predictions ===
    logger.info("Step 3: Generating LSOA predictions")
    try:
        predictions_df = generate_lsoa_predictions(model, sir_df, feature_df)
    except Exception as e:
        errors.append(f"Failed to generate predictions: {e}")
        return DeploymentResult(
            success=False,
            version=version,
            n_lsoas=n_lsoas,
            n_predictions=0,
            model_path=str(model_path),
            predictions_path="",
            api_model_path="",
            api_predictions_path="",
            model_promotion=None,
            predictions_promotion=None,
            errors=errors,
            duration_seconds=time.time() - start_time,
        )

    n_predictions = len(predictions_df)

    # === Step 4: Export to Parquet ===
    logger.info("Step 4: Exporting to Parquet")
    output_dir.mkdir(parents=True, exist_ok=True)
    predictions_path = output_dir / f"predictions_{version}.parquet"
    export_to_parquet(predictions_df, str(predictions_path))

    # === Step 5: Validation (optional) ===
    if not skip_validation:
        logger.info("Step 5: Validating before promotion")
        # Basic validation - ensure we have enough predictions
        if n_predictions < 100:
            errors.append(f"Too few predictions: {n_predictions}")
            return DeploymentResult(
                success=False,
                version=version,
                n_lsoas=n_lsoas,
                n_predictions=n_predictions,
                model_path=str(model_path),
                predictions_path=str(predictions_path),
                api_model_path="",
                api_predictions_path="",
                model_promotion=None,
                predictions_promotion=None,
                errors=errors,
                duration_seconds=time.time() - start_time,
            )

    # === Step 6: Promote to production ===
    logger.info("Step 6: Promoting to production")

    # Determine archive directories
    archive_models_dir = api_data_dir / "archive" / "models" if archive_old else None
    archive_predictions_dir = api_data_dir / "archive" / "predictions" if archive_old else None

    # Promote model
    model_result = promote_model(
        source_path=model_path,
        api_models_dir=api_data_dir / "models",
        archive_dir=archive_models_dir,
    )
    if not model_result.success:
        errors.append(f"Model promotion failed: {model_result.error}")

    # Promote predictions
    predictions_result = promote_predictions(
        source_path=predictions_path,
        api_predictions_dir=api_data_dir / "predictions",
        archive_dir=archive_predictions_dir,
    )
    if not predictions_result.success:
        errors.append(f"Predictions promotion failed: {predictions_result.error}")

    # === Step 7: Verify deployment ===
    logger.info("Step 7: Verifying deployment")
    verification = verify_deployment(api_data_dir)
    if not verification["ready"]:
        errors.append("Deployment verification failed: files not ready")

    # === Build result ===
    success = model_result.success and predictions_result.success and len(errors) == 0

    result = DeploymentResult(
        success=success,
        version=version,
        n_lsoas=n_lsoas,
        n_predictions=n_predictions,
        model_path=str(model_path),
        predictions_path=str(predictions_path),
        api_model_path=model_result.dest_path if model_result.success else "",
        api_predictions_path=predictions_result.dest_path if predictions_result.success else "",
        model_promotion=model_result,
        predictions_promotion=predictions_result,
        errors=errors,
        duration_seconds=time.time() - start_time,
    )

    result.log_summary()
    return result

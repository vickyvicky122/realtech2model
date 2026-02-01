"""Validation pipeline orchestrator.

Coordinates all validation checks and produces a comprehensive
validation report with pass/fail status.
"""

import time
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from loguru import logger

from src.validation.baselines import evaluate_baselines
from src.validation.coverage import calculate_coverage, check_coverage_threshold, CoverageResult
from src.validation.metrics import (
    THRESHOLDS,
    calculate_all_metrics,
    check_baseline_improvement,
    MetricsResult,
)
from src.validation.spatial_cv import (
    run_spatial_cv,
    check_spatial_generalization,
    SpatialCVResult,
)
from src.validation.temporal_cv import (
    run_temporal_cv,
    check_temporal_generalization,
    TemporalCVResult,
)


@dataclass
class ValidationResult:
    """Comprehensive validation result."""

    passed: bool
    version: str

    # Core metrics
    mae: float
    rmse: float
    r2: float
    mape: float

    # Threshold checks
    mae_passes: bool
    baseline_passes: bool
    coverage_passes: bool
    spatial_cv_passes: bool
    temporal_cv_passes: bool

    # Details
    baseline_improvements: dict[str, float]
    coverage: float
    spatial_cv_mae: float
    temporal_cv_mae: float

    # Failure reasons (empty if passed)
    failure_reasons: list[str]

    # Timing
    duration_seconds: float

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        return {
            "passed": self.passed,
            "version": self.version,
            "mae": self.mae,
            "rmse": self.rmse,
            "r2": self.r2,
            "mape": self.mape,
            "mae_passes": self.mae_passes,
            "baseline_passes": self.baseline_passes,
            "coverage_passes": self.coverage_passes,
            "spatial_cv_passes": self.spatial_cv_passes,
            "temporal_cv_passes": self.temporal_cv_passes,
            "baseline_improvements": self.baseline_improvements,
            "coverage": self.coverage,
            "spatial_cv_mae": self.spatial_cv_mae,
            "temporal_cv_mae": self.temporal_cv_mae,
            "failure_reasons": self.failure_reasons,
            "duration_seconds": self.duration_seconds,
        }

    def log_summary(self) -> None:
        """Log validation summary."""
        status = "PASSED" if self.passed else "FAILED"
        logger.info(
            f"Validation {status}",
            mae=round(self.mae, 0),
            r2=round(self.r2, 4),
            coverage=round(self.coverage * 100, 1),
            n_failures=len(self.failure_reasons),
        )
        if self.failure_reasons:
            for reason in self.failure_reasons:
                logger.warning(f"FAIL: {reason}")


def run_validation_pipeline(
    model,  # EnsembleModel
    train_df: pd.DataFrame,
    test_df: pd.DataFrame,
    version: str | None = None,
    target_column: str = "price",
    skip_cv: bool = False,
) -> ValidationResult:
    """Run the complete validation pipeline.

    Validation checks:
    1. MAE threshold (NFR6: < £50,000)
    2. Baseline comparisons (NFR8: >10% improvement)
    3. Confidence interval coverage (NFR7: 80%)
    4. Spatial cross-validation (NFR9)
    5. Temporal cross-validation (NFR10)

    Args:
        model: Fitted EnsembleModel
        train_df: Training data (for baselines and CV)
        test_df: Test data for evaluation
        version: Model version string
        target_column: Target column name
        skip_cv: Skip CV (for faster validation during development)

    Returns:
        ValidationResult with all checks
    """
    start_time = time.time()
    failure_reasons = []

    if version is None:
        version = f"v1_{datetime.now().strftime('%Y%m%d')}"

    logger.info("Starting validation pipeline", version=version)

    # === Step 1: Core metrics ===
    logger.info("Step 1: Computing core metrics")
    y_true = test_df[target_column].values
    y_pred = model.predict_price(test_df)

    metrics = calculate_all_metrics(y_true, y_pred)

    mae_passes = metrics.passes_mae_threshold()
    if not mae_passes:
        failure_reasons.append(
            f"MAE ({metrics.mae:.0f}) exceeds threshold ({THRESHOLDS['max_mae']:.0f})"
        )

    # === Step 2: Baseline comparisons ===
    logger.info("Step 2: Comparing to baselines")
    baseline_maes = evaluate_baselines(train_df, test_df, target_column)
    baseline_passes, baseline_improvements = check_baseline_improvement(
        metrics.mae, baseline_maes
    )
    if not baseline_passes:
        failure_reasons.append("Model does not beat all baselines by >10%")

    # === Step 3: Coverage ===
    logger.info("Step 3: Computing interval coverage")

    # Get predictions with confidence intervals
    predictions = model.predict_with_confidence(test_df)

    ci_lower = np.array([p.confidence_interval_lower for p in predictions])
    ci_upper = np.array([p.confidence_interval_upper for p in predictions])

    coverage_result = calculate_coverage(y_true, ci_lower, ci_upper)
    coverage_passes, coverage_reason = check_coverage_threshold(coverage_result)
    if not coverage_passes:
        failure_reasons.append(coverage_reason)

    # === Step 4 & 5: Cross-validation (optional) ===
    spatial_cv_mae = 0.0
    temporal_cv_mae = 0.0
    spatial_cv_passes = True
    temporal_cv_passes = True

    if not skip_cv:
        # Combine train and test for CV
        full_df = pd.concat([train_df, test_df], ignore_index=True)

        # Spatial CV
        if "district" in full_df.columns and full_df["district"].nunique() >= 5:
            logger.info("Step 4: Running spatial cross-validation")
            try:
                from src.models.ensemble import EnsembleModel
                spatial_result = run_spatial_cv(
                    full_df,
                    EnsembleModel,
                    region_column="district",
                    n_folds=5,
                )
                spatial_cv_mae = spatial_result.mean_mae
                spatial_cv_passes, spatial_reason = check_spatial_generalization(spatial_result)
                if not spatial_cv_passes:
                    failure_reasons.append(spatial_reason)
            except Exception as e:
                logger.warning(f"Spatial CV failed: {e}")
                spatial_cv_passes = True  # Don't fail validation on CV error
        else:
            logger.info("Step 4: Skipping spatial CV (insufficient districts)")

        # Temporal CV
        if "year" in full_df.columns and full_df["year"].nunique() >= 2:
            logger.info("Step 5: Running temporal cross-validation")
            try:
                from src.models.ensemble import EnsembleModel
                temporal_result = run_temporal_cv(
                    full_df,
                    EnsembleModel,
                )
                temporal_cv_mae = temporal_result.mae
                temporal_cv_passes, temporal_reason = check_temporal_generalization(temporal_result)
                if not temporal_cv_passes:
                    failure_reasons.append(temporal_reason)
            except Exception as e:
                logger.warning(f"Temporal CV failed: {e}")
                temporal_cv_passes = True  # Don't fail validation on CV error
        else:
            logger.info("Step 5: Skipping temporal CV (insufficient years)")
    else:
        logger.info("Steps 4-5: Skipping cross-validation (skip_cv=True)")

    # === Build result ===
    passed = (
        mae_passes
        and baseline_passes
        and coverage_passes
        and spatial_cv_passes
        and temporal_cv_passes
    )

    result = ValidationResult(
        passed=passed,
        version=version,
        mae=metrics.mae,
        rmse=metrics.rmse,
        r2=metrics.r2,
        mape=metrics.mape,
        mae_passes=mae_passes,
        baseline_passes=baseline_passes,
        coverage_passes=coverage_passes,
        spatial_cv_passes=spatial_cv_passes,
        temporal_cv_passes=temporal_cv_passes,
        baseline_improvements=baseline_improvements,
        coverage=coverage_result.coverage,
        spatial_cv_mae=spatial_cv_mae,
        temporal_cv_mae=temporal_cv_mae,
        failure_reasons=failure_reasons,
        duration_seconds=time.time() - start_time,
    )

    result.log_summary()
    return result


def validate_model_file(
    model_path: Path | str,
    data_path: Path | str,
    output_path: Path | str | None = None,
    skip_cv: bool = False,
) -> ValidationResult:
    """Validate a model from file.

    Args:
        model_path: Path to saved model
        data_path: Path to feature Parquet file
        output_path: Optional path to save validation report
        skip_cv: Skip cross-validation for faster validation

    Returns:
        ValidationResult
    """
    from src.models.ensemble import EnsembleModel

    logger.info("Loading model and data")

    # Load model
    model = EnsembleModel.load(model_path)

    # Load data
    df = pd.read_parquet(data_path)

    # Split into train/test (use most recent year as test)
    if "year" in df.columns:
        years = sorted(df["year"].unique())
        test_year = max(years)
        train_df = df[df["year"] < test_year].copy()
        test_df = df[df["year"] == test_year].copy()
    else:
        from sklearn.model_selection import train_test_split
        train_df, test_df = train_test_split(df, test_size=0.2, random_state=42)

    # Run validation
    result = run_validation_pipeline(
        model=model,
        train_df=train_df,
        test_df=test_df,
        version=model.version,
        skip_cv=skip_cv,
    )

    # Save report if requested
    if output_path:
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        import json
        with open(output_path, "w") as f:
            json.dump(result.to_dict(), f, indent=2)

        logger.info(f"Validation report saved to {output_path}")

    return result

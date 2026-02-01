"""Model validation module for realtech2.

This module provides:
- Metrics: MAE, RMSE, R2, MAPE calculations
- Baselines: Comparison models (hedonic, kNN, mean)
- Cross-validation: Spatial and temporal CV
- Coverage: Confidence interval coverage calculation
- ValidationPipeline: Full validation orchestration
"""

from src.validation.metrics import (
    calculate_mae,
    calculate_rmse,
    calculate_r2,
    calculate_mape,
    calculate_all_metrics,
)
from src.validation.coverage import calculate_coverage
from src.validation.validate import (
    ValidationResult,
    run_validation_pipeline,
)

__all__ = [
    "calculate_mae",
    "calculate_rmse",
    "calculate_r2",
    "calculate_mape",
    "calculate_all_metrics",
    "calculate_coverage",
    "ValidationResult",
    "run_validation_pipeline",
]

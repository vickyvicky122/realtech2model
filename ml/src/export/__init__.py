"""Export module for deploying models and predictions to production.

This module provides:
- Prediction generation for all LSOAs
- Investment signal computation
- GeoParquet export
- Model promotion to API
- Archival of old versions
"""

from src.export.predictions import (
    generate_lsoa_predictions,
    compute_investment_signal,
)
from src.export.promote import (
    promote_model,
    promote_predictions,
    archive_old_files,
)
from src.export.deploy import (
    run_deployment_pipeline,
    DeploymentResult,
)

__all__ = [
    "generate_lsoa_predictions",
    "compute_investment_signal",
    "promote_model",
    "promote_predictions",
    "archive_old_files",
    "run_deployment_pipeline",
    "DeploymentResult",
]

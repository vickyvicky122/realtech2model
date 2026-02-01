"""Model training module for realtech2 property valuation.

This module provides:
- XGBoostWrapper: XGBoost model for non-linear feature interactions
- SpatialModel: Simplified spatial model for location-based predictions
- EnsembleModel: Combined model for final predictions
- SIRClassifier: SIR compartment classifier for market dynamics
"""

# Lazy imports to avoid loading xgboost at import time
# (xgboost requires libomp which may not be available in all environments)


def __getattr__(name: str):
    """Lazy import of model classes."""
    if name == "XGBoostWrapper":
        from src.models.xgboost_wrapper import XGBoostWrapper
        return XGBoostWrapper
    elif name == "SpatialModel":
        from src.models.spatial_model import SpatialModel
        return SpatialModel
    elif name == "EnsembleModel":
        from src.models.ensemble import EnsembleModel
        return EnsembleModel
    elif name == "SIRClassifier":
        from src.models.sir import SIRClassifier
        return SIRClassifier
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


__all__ = [
    "XGBoostWrapper",
    "SpatialModel",
    "EnsembleModel",
    "SIRClassifier",
]

"""Prediction service for property valuations.

Combines the ML model with confidence calculations to produce
property price predictions with uncertainty quantification.
"""

from dataclasses import dataclass
from typing import Any, Optional
from loguru import logger

from src.ml.model_loader import ModelLoader
from src.ml.confidence import calculate_confidence_interval, calculate_confidence_score
from src.spatial.boundaries import validate_london_bounds


@dataclass
class PredictionResult:
    """Result of a property price prediction.

    Attributes:
        predicted_price: Point estimate of property value in £.
        confidence_interval: Tuple of (lower, upper) bounds in £.
        confidence: Confidence score from 0 (low) to 1 (high).
        lsoa_code: Optional LSOA code for the location.
    """

    predicted_price: float
    confidence_interval: tuple[float, float]
    confidence: float
    lsoa_code: Optional[str] = None

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            "predicted_price": self.predicted_price,
            "confidence_interval": list(self.confidence_interval),
            "confidence": self.confidence,
            "lsoa_code": self.lsoa_code,
        }


class Predictor:
    """Service for generating property valuations with confidence intervals.

    Uses the loaded ML model to generate predictions and calculates
    confidence intervals from kriging variance.
    """

    def __init__(self, model_loader: ModelLoader) -> None:
        """Initialize the predictor.

        Args:
            model_loader: ModelLoader instance with a loaded model.
        """
        self._model_loader = model_loader

    def predict(
        self,
        lng: float,
        lat: float,
        features: Optional[dict[str, Any]] = None,
        lsoa_code: Optional[str] = None,
    ) -> PredictionResult:
        """Generate a property valuation prediction.

        Uses GeoJSON coordinate order: longitude first, latitude second.

        Args:
            lng: Longitude (x-coordinate), range: -0.51 to 0.33.
            lat: Latitude (y-coordinate), range: 51.28 to 51.69.
            features: Optional property features dictionary.
            lsoa_code: Optional LSOA code to include in result.

        Returns:
            PredictionResult with price, interval, and confidence.

        Raises:
            ValueError: If coordinates are outside London bounds.
            RuntimeError: If model is not loaded.
        """
        # Validate coordinates
        if not validate_london_bounds(lng, lat):
            logger.warning(
                "Prediction rejected - coordinates outside London",
                lng=lng,
                lat=lat,
            )
            raise ValueError(
                f"Coordinates outside London bounds: lng={lng}, lat={lat}"
            )

        # Check model is loaded
        if not self._model_loader.is_loaded():
            logger.error("Prediction failed - model not loaded")
            raise RuntimeError("Model not loaded - predictions unavailable")

        model = self._model_loader.get_model()
        features = features or {}

        # Prepare input for model
        feature_values = list(features.values()) if features else []
        model_input = [[lng, lat] + feature_values]

        try:
            # Generate prediction and variance
            prediction = model.predict(model_input)
            variance = model.predict_variance(model_input)

            price = float(prediction[0])
            var = float(variance[0])

            # Calculate confidence metrics
            interval = calculate_confidence_interval(price, var)
            confidence = calculate_confidence_score(var)

            logger.debug(
                "Prediction generated",
                lng=lng,
                lat=lat,
                price=price,
                confidence=confidence,
            )

            return PredictionResult(
                predicted_price=round(price, 2),
                confidence_interval=interval,
                confidence=confidence,
                lsoa_code=lsoa_code,
            )

        except Exception as e:
            logger.error(
                "Prediction failed",
                lng=lng,
                lat=lat,
                error=str(e),
                error_type=type(e).__name__,
            )
            raise

    def is_available(self) -> bool:
        """Check if the predictor can generate predictions.

        Returns:
            True if model is loaded and predictions can be made.
        """
        return self._model_loader.is_loaded()

    def get_model_info(self) -> dict[str, Any]:
        """Get information about the underlying model.

        Returns:
            Dictionary with model metadata.
        """
        return self._model_loader.get_model_info()

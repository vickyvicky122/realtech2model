"""Mock ML model for testing without a real trained model.

Provides a MockEnsembleModel that generates plausible London
property prices based on location, useful for:
- Unit testing
- Development without trained models
- Demo purposes
"""

import pickle
import random
from pathlib import Path
from typing import List


# Central London coordinates for distance calculations
LONDON_CENTER_LNG = -0.1276
LONDON_CENTER_LAT = 51.5074


class MockEnsembleModel:
    """Mock ensemble model for testing purposes.

    Generates plausible London property prices based on:
    - Distance from central London (closer = more expensive)
    - Random variation to simulate model uncertainty
    """

    def __init__(self, seed: int = None) -> None:
        """Initialize the mock model.

        Args:
            seed: Optional random seed for reproducibility.
        """
        if seed is not None:
            random.seed(seed)
        self._base_price = 500000  # Base price in central London
        self._price_gradient = 1000000  # Price decrease per unit distance

    def predict(self, X: List[List[float]]) -> List[float]:
        """Generate plausible London property prices.

        Prices are higher near central London and decrease
        with distance. Random variation is added to simulate
        real model behavior.

        Args:
            X: List of feature vectors. First two elements must be
               [longitude, latitude].

        Returns:
            List of predicted prices in £.
        """
        predictions = []

        for features in X:
            lng, lat = features[0], features[1]

            # Calculate distance from central London
            distance = self._calculate_distance(lng, lat)

            # Base price decreases with distance
            base_price = self._base_price - (distance * self._price_gradient)
            base_price = max(200000, min(800000, base_price))

            # Add random variation (±10%)
            variation = random.gauss(0, base_price * 0.1)
            price = base_price + variation

            # Ensure reasonable bounds
            price = max(150000, min(1500000, price))
            predictions.append(round(price, 2))

        return predictions

    def predict_variance(self, X: List[List[float]]) -> List[float]:
        """Generate plausible kriging variance values.

        Variance is higher further from central London and
        in areas with less data (simulated).

        Args:
            X: List of feature vectors. First two elements must be
               [longitude, latitude].

        Returns:
            List of variance values.
        """
        variances = []

        for features in X:
            lng, lat = features[0], features[1]

            # Distance from center affects variance
            distance = self._calculate_distance(lng, lat)

            # Base variance increases with distance
            # Central London: low variance (~0.5e9)
            # Outskirts: high variance (~5e9)
            base_variance = 0.5e9 * (1 + distance * 10)

            # Add random variation
            variance = base_variance * random.uniform(0.8, 1.2)

            variances.append(variance)

        return variances

    def _calculate_distance(self, lng: float, lat: float) -> float:
        """Calculate approximate distance from central London.

        Uses simple Euclidean distance (sufficient for testing).

        Args:
            lng: Longitude.
            lat: Latitude.

        Returns:
            Distance in coordinate units.
        """
        return (
            (lng - LONDON_CENTER_LNG) ** 2 + (lat - LONDON_CENTER_LAT) ** 2
        ) ** 0.5


def create_test_model_file(
    output_dir: str = "api/data/models",
    version: int = 1,
    date: str = "20260201",
) -> str:
    """Create a test model pickle file.

    Args:
        output_dir: Directory to save the model file.
        version: Model version number.
        date: Date string in YYYYMMDD format.

    Returns:
        Path to the created model file.
    """
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    filename = f"ensemble_v{version}_{date}.pkl"
    filepath = output_path / filename

    model = MockEnsembleModel(seed=42)

    with open(filepath, "wb") as f:
        pickle.dump(model, f)

    return str(filepath)


if __name__ == "__main__":
    # Generate test model when run directly
    filepath = create_test_model_file()
    print(f"Test model saved to: {filepath}")

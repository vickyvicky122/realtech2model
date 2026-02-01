# Story 1.3: ML Model Loading & Prediction Service

Status: ready-for-dev

## Story

As a **developer**,
I want **a model loader that loads pickle files and a prediction service that generates valuations with confidence intervals**,
so that **the API can serve property predictions**.

## Acceptance Criteria

1. **AC1**: Given a versioned model file exists at `api/data/models/ensemble_v1_*.pkl`, when the API starts, then the model loader loads the latest model version into memory.

2. **AC2**: Given a loaded model and valid input features (lat, lng, property features), when I call `predictor.predict(lat, lng, features)`, then it returns a prediction with `predicted_price`, `confidence_interval` (tuple), and `confidence` score.

3. **AC3**: Given the prediction service, when calculating confidence intervals, then it uses kriging variance to produce calibrated intervals (targeting 80% coverage).

4. **AC4**: Given no model file exists, when the API starts, then it logs an error and the /predict endpoint returns 503 Service Unavailable.

## Tasks / Subtasks

- [ ] **Task 1: Create Model Loader Module** (AC: 1, 4)
  - [ ] 1.1: Create `api/src/ml/model_loader.py` with ModelLoader class
  - [ ] 1.2: Implement `load_latest_model()` that finds newest versioned pickle file
  - [ ] 1.3: Implement version parsing from filename pattern `ensemble_v{N}_{YYYYMMDD}.pkl`
  - [ ] 1.4: Handle missing model files gracefully with logging
  - [ ] 1.5: Implement `is_loaded()` method for health checks
  - [ ] 1.6: Implement `get_model_info()` for version/timestamp metadata

- [ ] **Task 2: Create Confidence Calculator** (AC: 3)
  - [ ] 2.1: Create `api/src/ml/confidence.py` with confidence calculation functions
  - [ ] 2.2: Implement `calculate_confidence_interval(prediction, variance)` function
  - [ ] 2.3: Implement `calculate_confidence_score(variance)` function (0-1 scale)
  - [ ] 2.4: Target 80% coverage calibration for intervals
  - [ ] 2.5: Document kriging variance interpretation

- [ ] **Task 3: Create Predictor Service** (AC: 2, 3)
  - [ ] 3.1: Create `api/src/ml/predictor.py` with Predictor class
  - [ ] 3.2: Implement `predict(lng, lat, features)` method using [lng, lat] order
  - [ ] 3.3: Return PredictionResult with predicted_price, confidence_interval, confidence
  - [ ] 3.4: Integrate with confidence calculator for interval generation
  - [ ] 3.5: Add input validation for coordinate bounds

- [ ] **Task 4: Create Mock Model for Testing** (AC: 1, 2)
  - [ ] 4.1: Create `api/src/ml/mock_model.py` with MockEnsembleModel class
  - [ ] 4.2: Implement `predict()` that returns plausible London prices
  - [ ] 4.3: Implement `predict_variance()` for kriging variance simulation
  - [ ] 4.4: Create script to generate test pickle file

- [ ] **Task 5: Create Pydantic Schemas** (AC: 2)
  - [ ] 5.1: Create `api/src/models/prediction.py` with PredictionResult schema
  - [ ] 5.2: Define PropertyFeatures input schema
  - [ ] 5.3: Define PredictionRequest schema with lng, lat, features

- [ ] **Task 6: Integration with FastAPI** (AC: 1, 4)
  - [ ] 6.1: Update `api/src/main.py` to initialize ModelLoader on startup
  - [ ] 6.2: Store model in app.state for route access
  - [ ] 6.3: Update health check to include model_loaded status
  - [ ] 6.4: Create dependency injection for Predictor

- [ ] **Task 7: Unit Tests** (AC: 1, 2, 3, 4)
  - [ ] 7.1: Create `api/src/ml/model_loader.test.py`
  - [ ] 7.2: Create `api/src/ml/predictor.test.py`
  - [ ] 7.3: Create `api/src/ml/confidence.test.py`
  - [ ] 7.4: Test model loading with valid/missing files
  - [ ] 7.5: Test prediction output format
  - [ ] 7.6: Test confidence interval calculation

## Dev Notes

### CRITICAL: Coordinate Order Convention

**All coordinates use GeoJSON convention: [longitude, latitude]**

```python
# CORRECT - lng first, lat second
predictor.predict(lng=-0.1276, lat=51.5074, features={...})

# WRONG - lat first
predictor.predict(lat=51.5074, lng=-0.1276, features={...})
```

### Model File Naming Convention

```
api/data/models/ensemble_v{version}_{YYYYMMDD}.pkl

Examples:
- ensemble_v1_20260201.pkl
- ensemble_v2_20260415.pkl
```

### Model Loader Pattern

```python
# api/src/ml/model_loader.py
import glob
import pickle
import re
from pathlib import Path
from typing import Any, Optional
from loguru import logger


class ModelLoader:
    """Loads and manages ML model lifecycle."""

    def __init__(self, models_dir: str = "api/data/models"):
        self._models_dir = Path(models_dir)
        self._model: Optional[Any] = None
        self._model_info: dict = {}

    def load_latest_model(self) -> bool:
        """Load the latest versioned model from disk.

        Returns:
            True if model loaded successfully, False otherwise.
        """
        pattern = str(self._models_dir / "ensemble_v*_*.pkl")
        model_files = glob.glob(pattern)

        if not model_files:
            logger.error("No model files found", pattern=pattern)
            return False

        # Sort by version and date to get latest
        latest = max(model_files, key=self._parse_version_key)

        try:
            with open(latest, "rb") as f:
                self._model = pickle.load(f)
            self._model_info = self._extract_model_info(latest)
            logger.info("Model loaded successfully", **self._model_info)
            return True
        except Exception as e:
            logger.error("Failed to load model", path=latest, error=str(e))
            return False

    def is_loaded(self) -> bool:
        """Check if model is loaded."""
        return self._model is not None

    def get_model(self) -> Any:
        """Get the loaded model."""
        if not self.is_loaded():
            raise RuntimeError("Model not loaded")
        return self._model
```

### Predictor Service Pattern

```python
# api/src/ml/predictor.py
from dataclasses import dataclass
from typing import Optional
from src.ml.model_loader import ModelLoader
from src.ml.confidence import calculate_confidence_interval, calculate_confidence_score
from src.spatial.boundaries import validate_london_bounds


@dataclass
class PredictionResult:
    """Result of a property price prediction."""
    predicted_price: float
    confidence_interval: tuple[float, float]
    confidence: float
    lsoa_code: Optional[str] = None


class Predictor:
    """Service for generating property valuations."""

    def __init__(self, model_loader: ModelLoader):
        self._model_loader = model_loader

    def predict(
        self,
        lng: float,
        lat: float,
        features: dict,
    ) -> PredictionResult:
        """Generate a property valuation prediction.

        Args:
            lng: Longitude (x-coordinate).
            lat: Latitude (y-coordinate).
            features: Property features dict.

        Returns:
            PredictionResult with price, interval, and confidence.

        Raises:
            ValueError: If coordinates outside London bounds.
            RuntimeError: If model not loaded.
        """
        if not validate_london_bounds(lng, lat):
            raise ValueError("Coordinates outside London bounds")

        if not self._model_loader.is_loaded():
            raise RuntimeError("Model not loaded")

        model = self._model_loader.get_model()

        # Generate prediction
        prediction = model.predict([[lng, lat, *features.values()]])
        variance = model.predict_variance([[lng, lat, *features.values()]])

        price = float(prediction[0])
        interval = calculate_confidence_interval(price, variance[0])
        confidence = calculate_confidence_score(variance[0])

        return PredictionResult(
            predicted_price=price,
            confidence_interval=interval,
            confidence=confidence,
        )
```

### Confidence Calculation

```python
# api/src/ml/confidence.py
import math
from typing import Tuple

# Z-score for 80% confidence interval (two-tailed)
Z_80 = 1.282


def calculate_confidence_interval(
    prediction: float,
    variance: float,
    coverage: float = 0.80,
) -> Tuple[float, float]:
    """Calculate prediction interval from kriging variance.

    Args:
        prediction: Point prediction value.
        variance: Kriging variance.
        coverage: Target coverage probability (default 80%).

    Returns:
        Tuple of (lower_bound, upper_bound).
    """
    std_dev = math.sqrt(max(variance, 0))
    margin = Z_80 * std_dev

    lower = max(0, prediction - margin)  # Price can't be negative
    upper = prediction + margin

    return (round(lower, 2), round(upper, 2))


def calculate_confidence_score(variance: float, max_variance: float = 1e10) -> float:
    """Convert variance to 0-1 confidence score.

    Lower variance = higher confidence.

    Args:
        variance: Kriging variance value.
        max_variance: Maximum expected variance for normalization.

    Returns:
        Confidence score between 0 and 1.
    """
    if variance <= 0:
        return 1.0
    if variance >= max_variance:
        return 0.0

    # Inverse relationship: high variance = low confidence
    confidence = 1.0 - (variance / max_variance)
    return round(max(0.0, min(1.0, confidence)), 2)
```

### Pydantic Schemas

```python
# api/src/models/prediction.py
from pydantic import BaseModel, Field
from typing import Optional


class PropertyFeatures(BaseModel):
    """Input features for property prediction."""
    property_type: str = Field(..., description="detached/semi/terraced/flat")
    bedrooms: int = Field(..., ge=0, le=10)
    bathrooms: int = Field(..., ge=0, le=10)
    floor_area_sqm: Optional[float] = Field(None, ge=10, le=1000)


class PredictionRequest(BaseModel):
    """Request body for /predict endpoint."""
    lng: float = Field(..., ge=-0.51, le=0.33, description="Longitude")
    lat: float = Field(..., ge=51.28, le=51.69, description="Latitude")
    features: PropertyFeatures


class PredictionResponse(BaseModel):
    """Response from /predict endpoint."""
    predicted_price: float
    confidence_interval: tuple[float, float]
    confidence: float = Field(..., ge=0, le=1)
    lsoa_code: Optional[str] = None
```

### Mock Model for Testing

```python
# api/src/ml/mock_model.py
import random
from typing import List


class MockEnsembleModel:
    """Mock model for testing without real ML model."""

    def predict(self, X: List[List[float]]) -> List[float]:
        """Generate plausible London property prices."""
        predictions = []
        for features in X:
            lng, lat = features[0], features[1]
            # Base price varies by location (central = more expensive)
            distance_from_center = ((lng + 0.1276)**2 + (lat - 51.5074)**2) ** 0.5
            base_price = 500000 - (distance_from_center * 1000000)
            base_price = max(200000, min(800000, base_price))
            # Add some randomness
            price = base_price + random.gauss(0, 50000)
            predictions.append(price)
        return predictions

    def predict_variance(self, X: List[List[float]]) -> List[float]:
        """Generate plausible variance values."""
        variances = []
        for features in X:
            # Higher variance further from center
            lng, lat = features[0], features[1]
            distance = ((lng + 0.1276)**2 + (lat - 51.5074)**2) ** 0.5
            base_variance = 1e9 * (0.5 + distance * 2)
            variances.append(base_variance)
        return variances
```

### File Structure After This Story

```
api/
├── src/
│   ├── ml/
│   │   ├── __init__.py
│   │   ├── model_loader.py         # Model loading and versioning
│   │   ├── model_loader.test.py    # Co-located tests
│   │   ├── predictor.py            # Prediction service
│   │   ├── predictor.test.py       # Co-located tests
│   │   ├── confidence.py           # Confidence interval calculation
│   │   ├── confidence.test.py      # Co-located tests
│   │   └── mock_model.py           # Mock model for testing
│   ├── models/
│   │   ├── __init__.py
│   │   ├── schemas.py              # Existing schemas
│   │   └── prediction.py           # NEW: Prediction schemas
│   ├── main.py                     # Updated: ModelLoader init
│   └── ...
├── data/
│   └── models/
│       └── ensemble_v1_20260201.pkl  # Test model file
└── pyproject.toml
```

### Dependencies

No new dependencies required - uses existing:
- `joblib` (or built-in `pickle`)
- `pydantic` (already installed)
- `loguru` (already installed)

### Integration with FastAPI

```python
# api/src/main.py - additions
from src.ml.model_loader import ModelLoader
from src.ml.predictor import Predictor

@asynccontextmanager
async def lifespan(app: FastAPI):
    # ... existing setup ...

    # Initialize ML model loader
    model_loader = ModelLoader()
    model_loaded = model_loader.load_latest_model()
    app.state.model_loader = model_loader
    app.state.predictor = Predictor(model_loader) if model_loaded else None

    if model_loaded:
        logger.info("ML model loaded", **model_loader.get_model_info())
    else:
        logger.warning("ML model not loaded - predictions unavailable")

    yield
    # ... cleanup ...
```

### Architecture Compliance

| Requirement | Implementation |
|-------------|----------------|
| ML model storage: Pickle/Joblib | `model_loader.py` with pickle loading |
| Coordinate order: [lng, lat] | Enforced in predictor.predict() |
| Confidence intervals: kriging variance | `confidence.py` with 80% coverage |
| Python naming: snake_case | All functions and variables |
| Tests: co-located | `*.test.py` next to source files |
| Logging: Loguru with context | All operations logged |

### Previous Story Learnings (from 1.2)

1. **Singleton pattern works well** - ModelLoader can use similar pattern
2. **Health check integration** - Model status should be included
3. **[lng, lat] order critical** - Must be enforced in predictor interface
4. **Comprehensive test coverage** - Include edge cases for missing files

### References

- [Source: docs/planning-artifacts/architecture.md#ML Model Storage]
- [Source: docs/planning-artifacts/architecture.md#Coordinate Standards]
- [Source: docs/planning-artifacts/architecture.md#Project Structure]
- [Source: docs/planning-artifacts/epics.md#Story 1.3]

## Dev Agent Record

### Agent Model Used

(To be filled by dev agent)

### Debug Log References

(To be filled by dev agent)

### Completion Notes List

(To be filled by dev agent)

### File List

(To be filled by dev agent - list all files created/modified)

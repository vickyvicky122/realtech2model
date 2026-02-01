# Story 1.3: ML Model Loading & Prediction Service

## Story Overview

| Field | Value |
|-------|-------|
| **Epic** | 1 - Project Foundation & Core Prediction API |
| **Story ID** | 1.3 |
| **Status** | review |
| **Created** | 2026-02-01 |
| **Completed** | 2026-02-01 |

## Description

As a **developer**, I want a **model loading and prediction service** so that **the API can serve property valuations with confidence intervals**.

## Acceptance Criteria

- [x] ModelLoader class loads versioned pickle files from `api/data/models/`
- [x] Model file naming convention: `ensemble_v{version}_{YYYYMMDD}.pkl`
- [x] Predictor class wraps model for predictions with coordinate validation
- [x] PredictionResult includes: predicted_price, confidence_interval, confidence score, lsoa_code
- [x] Confidence intervals use 80% coverage (z=1.282)
- [x] Coordinates validated against London bounds before prediction
- [x] Unit tests achieve >90% coverage
- [x] FastAPI startup initializes model loader

## Implementation Summary

### Task 1: Create ModelLoader Class
**Status:** Complete

Created `api/src/ml/model_loader.py` with:
- Singleton-like pattern for model management
- Versioned pickle file loading with pattern `ensemble_v{version}_{YYYYMMDD}.pkl`
- Version sorting to load the latest model (highest version, then newest date)
- Methods: `load_latest_model()`, `get_model()`, `get_model_info()`, `is_loaded()`, `unload()`
- Graceful handling of missing or corrupted model files

### Task 2: Create Confidence Module
**Status:** Complete

Created `api/src/ml/confidence.py` with:
- `Z_80 = 1.282` constant for 80% confidence interval
- `DEFAULT_MAX_VARIANCE = 1e10` for confidence score scaling
- `calculate_confidence_interval(prediction, variance)` - returns (lower, upper) tuple
- `calculate_confidence_score(variance, max_variance)` - returns 0-1 score
- `variance_to_std_error(variance)` - converts variance to standard error
- `interval_width(lower, upper)` and `interval_as_percentage(prediction, lower, upper)`
- Proper clamping: lower bounds never negative, scores always 0-1, results rounded to 2 decimal places

### Task 3: Create Predictor Service
**Status:** Complete

Created `api/src/ml/predictor.py` with:
- `PredictionResult` dataclass with fields: predicted_price, confidence_interval, confidence, lsoa_code
- `Predictor` class wrapping ModelLoader
- `predict(lng, lat, features, lsoa_code)` method with London bounds validation
- `is_available()` and `get_model_info()` methods
- Raises `ValueError` for coordinates outside London bounds
- Raises `RuntimeError` if model not loaded

### Task 4: Create Mock Model for Testing
**Status:** Complete

Created `api/src/ml/mock_model.py` with:
- `MockEnsembleModel` class implementing `predict()` and `predict_variance()`
- Reproducible outputs via seed parameter
- Central London bias (higher prices, lower variance near center)
- Realistic London property prices (200k-800k GBP range)
- `create_test_model_file()` helper for generating test pickle files

### Task 5: Create Pydantic Schemas
**Status:** Complete

Created `api/src/models/prediction.py` with:
- `PropertyFeatures` - property_type, bedrooms, bathrooms, floor_area_sqm
- `PredictionRequest` - lng, lat (with London bounds validation), features
- `PredictionResponse` - predicted_price, confidence_interval, confidence, lsoa_code
- `PredictionError` - error, code, details for error responses
- Full Field validation with ge/le constraints matching London bounds

### Task 6: Update FastAPI Main Module
**Status:** Complete

Updated `api/src/main.py` with:
- Import ModelLoader and Predictor
- Initialize ModelLoader in lifespan handler
- Call `load_latest_model()` at startup
- Store `model_loader` and `predictor` in `app.state`
- Add `get_predictor()` and `get_model_loader()` dependency functions
- Update `/health` endpoint to report `model_loaded` status
- Graceful degradation: predictor is None if model fails to load

### Task 7: Create Unit Tests
**Status:** Complete

Created comprehensive test files:

**`api/src/ml/model_loader.test.py`** (18 tests):
- ModelLoader initialization (default/custom path)
- Loading single and multiple model versions
- Version and date sorting logic
- Handling missing/corrupted files
- get_model() and get_model_info() behavior
- is_loaded() state transitions
- unload() cleanup
- Version parsing from filenames

**`api/src/ml/confidence.test.py`** (22 tests):
- calculate_confidence_interval with various variances
- 80% coverage verification (Z=1.282)
- Lower bound clamping to zero
- calculate_confidence_score scaling and clamping
- variance_to_std_error conversion
- interval_width and interval_as_percentage calculations
- Edge cases: zero, negative, max variance

**`api/src/ml/predictor.test.py`** (19 tests):
- PredictionResult dataclass creation and to_dict()
- Predictor initialization
- Predictions for central London and outskirts
- LSOA code passthrough
- Coordinate validation (outside bounds, swapped coordinates)
- Model not loaded error handling
- Consistency checks (central more expensive, higher confidence)
- Positive price validation

## Files Created

| File | Purpose |
|------|---------|
| `api/src/ml/__init__.py` | Module exports |
| `api/src/ml/model_loader.py` | Versioned model loading |
| `api/src/ml/confidence.py` | Confidence interval calculations |
| `api/src/ml/predictor.py` | Prediction service |
| `api/src/ml/mock_model.py` | Test model implementation |
| `api/src/models/prediction.py` | Pydantic request/response schemas |
| `api/src/ml/model_loader.test.py` | ModelLoader unit tests |
| `api/src/ml/confidence.test.py` | Confidence module unit tests |
| `api/src/ml/predictor.test.py` | Predictor unit tests |

## Files Modified

| File | Changes |
|------|---------|
| `api/src/main.py` | Added ML initialization, health check updates |

## Dependencies

No new dependencies required - uses standard library (pickle, math, glob, re, dataclasses) and existing project dependencies.

## Notes

- Test model file generation (`create_test_model_file()`) requires dependencies to be installed (`pip install -e .`)
- The mock model provides realistic London property price behavior for testing
- Production models should follow the naming convention: `ensemble_v{version}_{YYYYMMDD}.pkl`
- Model loading is fault-tolerant: API starts in degraded mode if model unavailable

## Review Checklist

- [x] All acceptance criteria met
- [x] Unit tests written for all new code
- [x] Code follows project patterns (co-located tests, type hints)
- [x] No hardcoded secrets or credentials
- [x] Error handling implemented
- [x] Logging added for key operations

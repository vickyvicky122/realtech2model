# Story 5.3: Model Training Pipeline

Status: review

## Story

As a **data scientist**,
I want **to retrain the RCK + XGBoost ensemble model**,
So that **predictions reflect current market conditions**.

## Acceptance Criteria

1. **AC1**: Given processed feature data, when training pipeline runs, then it trains the Regression-Cokriging component for spatial correlation
2. **AC2**: Given processed feature data, when training pipeline runs, then it trains the XGBoost component for non-linear interactions
3. **AC3**: Given both model components, when ensemble is created, then predictions combine RCK and XGBoost outputs
4. **AC4**: Given training process, when complete, then model is saved to `ml/outputs/` with version tag (e.g., `ensemble_v2_20260201.pkl`)
5. **AC5**: Given training, when SIR compartments are computed, then each LSOA is classified as S, I, or R based on price dynamics

## Tasks / Subtasks

- [x] Task 1: Create model module structure (AC: #4)
  - [x] 1.1: Create `ml/src/models/__init__.py`
  - [x] 1.2: Create directory structure: `ml/outputs/`
  - [x] 1.3: Set up base model interface

- [x] Task 2: Implement XGBoost wrapper (AC: #2)
  - [x] 2.1: Create `ml/src/models/xgboost_wrapper.py`
  - [x] 2.2: Implement fit() method with feature columns
  - [x] 2.3: Implement predict() method returning price predictions
  - [x] 2.4: Add hyperparameter configuration

- [x] Task 3: Implement spatial model (simplified RCK) (AC: #1)
  - [x] 3.1: Create `ml/src/models/spatial_model.py`
  - [x] 3.2: Implement LSOA-level spatial averaging (MVP approach)
  - [x] 3.3: Calculate kriging-like variance estimates
  - [x] 3.4: Handle out-of-sample predictions

- [x] Task 4: Implement ensemble model (AC: #3)
  - [x] 4.1: Create `ml/src/models/ensemble.py`
  - [x] 4.2: Combine XGBoost and spatial model predictions
  - [x] 4.3: Implement confidence interval calculation
  - [x] 4.4: Add model versioning support

- [x] Task 5: Implement SIR classifier (AC: #5)
  - [x] 5.1: Create `ml/src/models/sir.py`
  - [x] 5.2: Implement compartment classification logic (S/I/R)
  - [x] 5.3: Calculate transition probabilities
  - [x] 5.4: Compute market heat metrics

- [x] Task 6: Create training pipeline orchestrator (AC: #1-5)
  - [x] 6.1: Create `ml/src/models/train.py`
  - [x] 6.2: Implement `run_training_pipeline(input_path, output_dir)`
  - [x] 6.3: Chain: load → split → train XGB → train spatial → ensemble → SIR → save
  - [x] 6.4: Add progress logging and model metrics

- [x] Task 7: Create CLI entry point (AC: #1-5)
  - [x] 7.1: Create `ml/src/models/cli.py`
  - [x] 7.2: Accept arguments: --input, --output-dir, --version-tag
  - [x] 7.3: Add to pyproject.toml scripts

- [x] Task 8: Create unit tests (AC: #1-5)
  - [x] 8.1: Create `ml/src/models/test_xgboost.py`
  - [x] 8.2: Create `ml/src/models/test_sir.py`
  - [x] 8.3: Test ensemble integration

## Dev Notes

### Input Schema (from Story 5-2)

```python
# From features Parquet
feature_columns = [
    # Identifiers
    "transaction_id",
    "lsoa_code",
    "date",
    "latitude",
    "longitude",

    # Target
    "price",
    "log_price",

    # Hedonic features
    "property_type_D", "property_type_S", "property_type_T",
    "property_type_F", "property_type_O",
    "is_freehold",
    "is_new_build",

    # Temporal features
    "year", "month", "quarter",
    "day_of_week", "is_weekend", "days_since_2000",
    "price_trend_30d", "price_trend_90d",

    # Spatial features
    "lsoa_median_price", "lsoa_mean_price",
    "lsoa_transaction_count", "lsoa_price_std",
    "price_vs_lsoa_median",
    "district_median_price", "district_transaction_count",
    "district_encoded",
]
```

### Output Schema

```python
# Model outputs (saved to ml/outputs/)
ensemble_model = {
    "xgboost": XGBRegressor,         # Fitted XGBoost model
    "spatial": SpatialModel,          # Fitted spatial model
    "feature_columns": list[str],     # Feature names in order
    "version": str,                   # e.g., "v2_20260201"
    "metrics": {
        "train_mae": float,
        "train_rmse": float,
        "train_r2": float,
    }
}

# SIR classifications (per LSOA)
sir_output = {
    "lsoa_code": str,
    "compartment": str,  # "S", "I", or "R"
    "transition_prob": float,  # Probability of S→I transition
    "price_growth_1y": float,  # 1-year price growth rate
    "price_growth_3y": float,  # 3-year price growth rate
}
```

### SIR Classification Logic

Based on price dynamics over 3 years:
- **Susceptible (S)**: Low recent growth (<5%), stable prices
- **Infected (I)**: High current growth (>10%), prices rising rapidly
- **Recovered (R)**: Growth slowing, prices plateaued after peak

Transition probability S→I calculated from:
- Neighboring LSOA compartments (spatial contagion)
- Current anomaly score (undervaluation)
- Infrastructure investments (if available)

### Directory Structure

```
ml/src/models/
├── __init__.py
├── xgboost_wrapper.py   # XGBoost model wrapper
├── spatial_model.py     # Simplified spatial/kriging model
├── ensemble.py          # Combined model
├── sir.py               # SIR compartment classifier
├── train.py             # Training pipeline orchestrator
├── cli.py               # CLI entry point
└── test_*.py            # Tests
```

### Dependencies

Already in pyproject.toml:
- xgboost>=2.1.0
- scikit-learn>=1.6.0
- joblib>=1.4.0
- pandas, numpy

### References

- [Source: docs/planning-artifacts/prd.md] FR24 (model retraining)
- [Source: docs/planning-artifacts/architecture.md] Model lifecycle management

## Dev Agent Record

### Agent Model Used

Claude Opus 4.5 (claude-opus-4-5-20251101)

### Debug Log References

- 17 unit tests created for SIR classifier
- 14 unit tests created for XGBoost wrapper (requires libomp to run)
- XGBoost tests require `brew install libomp` for OpenMP support

### Completion Notes List

- Created modular model training pipeline with XGBoost + spatial ensemble
- `xgboost_wrapper.py` - XGBoost model with configurable hyperparameters
- `spatial_model.py` - LSOA-level spatial averaging (simplified RCK for MVP)
- `ensemble.py` - Weighted combination (70% XGBoost, 30% spatial) with confidence intervals
- `sir.py` - SIR compartment classifier based on price growth dynamics
- `train.py` - Full pipeline: load → split → train → evaluate → SIR → save
- CLI: `train-model --input features.parquet --output-dir outputs/`
- Lazy imports in __init__.py to avoid xgboost loading issues
- Model outputs versioned with date tags (e.g., `ensemble_v1_20260201.pkl`)

### File List

- `ml/src/models/__init__.py` (created) - Lazy imports for model classes
- `ml/src/models/xgboost_wrapper.py` (created) - XGBoost model wrapper
- `ml/src/models/spatial_model.py` (created) - Spatial model with LSOA statistics
- `ml/src/models/ensemble.py` (created) - Combined ensemble model
- `ml/src/models/sir.py` (created) - SIR compartment classifier
- `ml/src/models/train.py` (created) - Training pipeline orchestrator
- `ml/src/models/cli.py` (created) - CLI entry point
- `ml/src/models/test_xgboost.py` (created) - 14 XGBoost tests
- `ml/src/models/test_sir.py` (created) - 17 SIR tests
- `ml/outputs/.gitkeep` (created) - Output directory
- `ml/pyproject.toml` (modified) - Added train-model script
- `ml/README.md` (created) - ML module documentation

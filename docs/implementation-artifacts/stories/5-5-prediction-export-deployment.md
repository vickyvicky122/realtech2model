# Story 5.5: Prediction Export & Deployment

Status: review

## Story

As an **admin**,
I want **to export validated predictions to production format**,
So that **the API serves updated data**.

## Acceptance Criteria

1. **AC1**: Given a validated model, when export runs, then predictions are generated for all ~5,000 London LSOAs
2. **AC2**: Given LSOA predictions, when exported, then output is GeoParquet format with: lsoa_code, predicted_price, confidence_interval, confidence, compartment, transition_prob, yield_pct, anomaly_score, signal
3. **AC3**: Given exported predictions, when saved, then file is placed in `api/data/predictions/` with version tag
4. **AC4**: Given validated model file, when promoted, then it's copied to `api/data/models/` for API to load
5. **AC5**: Given new data in production locations, when API restarts, then it loads the latest model and predictions automatically
6. **AC6**: Given successful deployment, when complete, then old model/prediction files are archived (not deleted)

## Tasks / Subtasks

- [x] Task 1: Create export module structure (AC: #1, #2)
  - [x] 1.1: Create `ml/src/export/__init__.py`
  - [x] 1.2: Create `ml/src/export/predictions.py` - LSOA prediction export
  - [x] 1.3: Define output schema matching API requirements

- [x] Task 2: Implement LSOA prediction generator (AC: #1)
  - [x] 2.1: Load trained model and SIR classifications
  - [x] 2.2: Generate predictions for all unique LSOAs in data
  - [x] 2.3: Compute investment signals based on compartment + metrics

- [x] Task 3: Implement GeoParquet export (AC: #2)
  - [x] 3.1: Export function in `predictions.py`
  - [x] 3.2: Format output with required columns
  - [x] 3.3: Add version tag to filename

- [x] Task 4: Implement model promotion (AC: #4)
  - [x] 4.1: Create `ml/src/export/promote.py`
  - [x] 4.2: Copy model to `api/data/models/`
  - [x] 4.3: Copy predictions to `api/data/predictions/`
  - [x] 4.4: Verify files are valid before promotion

- [x] Task 5: Implement archival (AC: #6)
  - [x] 5.1: Create archive directory structure
  - [x] 5.2: Move old files to archive with timestamp
  - [x] 5.3: Keep last N versions in production

- [x] Task 6: Create deployment orchestrator (AC: #1-6)
  - [x] 6.1: Create `ml/src/export/deploy.py`
  - [x] 6.2: Chain: load → generate → export → promote → archive → verify
  - [x] 6.3: Error handling with detailed failure messages

- [x] Task 7: Create CLI and tests (AC: #1-6)
  - [x] 7.1: Create `ml/src/export/cli.py`
  - [x] 7.2: Accept arguments: --model, --sir, --data, --api-dir
  - [x] 7.3: Create unit tests (10 tests)
  - [x] 7.4: Add to pyproject.toml scripts

## Dev Notes

### Output Schema (for API consumption)

```python
# GeoParquet columns for api/data/predictions/
prediction_columns = [
    "lsoa_code",           # E01000001
    "predicted_price",     # 450000
    "confidence_interval_lower",  # 405000
    "confidence_interval_upper",  # 495000
    "confidence",          # 0.82
    "compartment",         # "S", "I", or "R"
    "transition_prob",     # 0.35
    "yield_pct",           # 5.8 (placeholder for MVP)
    "anomaly_score",       # -12.3
    "market_heat",         # 0.65
    "signal",              # "STRONG_BUY", "BUY", "HOLD", "AVOID", "SELL"
    "signal_reason",       # "Undervalued by 12%..."
]
```

### Investment Signal Logic

```python
def compute_signal(compartment, transition_prob, yield_pct, anomaly_score, confidence):
    if confidence < 0.5:
        return "FILTERED", "Low prediction confidence"

    if compartment == "S":
        if transition_prob > 0.3 and anomaly_score < -10:
            return "STRONG_BUY", f"Undervalued by {abs(anomaly_score):.0f}%, high transition probability"
        elif transition_prob > 0.2 or anomaly_score < -5:
            return "BUY", "Susceptible with growth potential"
        else:
            return "HOLD", "Stable area, monitor for changes"

    elif compartment == "I":
        return "HOLD", "Currently in growth phase"

    else:  # R
        if anomaly_score > 10:
            return "SELL", f"Overvalued by {anomaly_score:.0f}%"
        else:
            return "AVOID", "Growth phase complete"
```

### Directory Structure

```
ml/src/export/
├── __init__.py
├── predictions.py    # LSOA prediction generation
├── to_parquet.py     # GeoParquet export
├── promote.py        # Model/prediction promotion
├── deploy.py         # Deployment orchestration
├── cli.py            # CLI entry point
└── test_*.py         # Tests

api/data/
├── models/           # Production models
│   └── ensemble_v1_20260201.pkl
├── predictions/      # Production predictions
│   └── predictions_v1_20260201.parquet
└── archive/          # Archived versions
    ├── models/
    └── predictions/
```

### Deployment Flow

1. Load validated model from `ml/outputs/`
2. Load feature data to get all unique LSOAs
3. Generate predictions for each LSOA
4. Compute investment signals
5. Export to GeoParquet
6. Validate output file
7. Archive current production files
8. Copy new files to production locations
9. Verify API can load new files

### References

- [Source: docs/planning-artifacts/prd.md] FR26 (pre-computed predictions)
- [Source: docs/planning-artifacts/architecture.md] Model lifecycle management

## Dev Agent Record

### Agent Model Used

Claude Opus 4.5 (claude-opus-4-5-20251101)

### Debug Log References

- 10 unit tests created for investment signal computation
- All tests pass

### Completion Notes List

- Created complete deployment pipeline for model promotion to API
- `predictions.py` - LSOA prediction generation with investment signals
- `promote.py` - Model/prediction promotion with file validation
- `deploy.py` - Full pipeline orchestration: load → generate → export → promote → verify
- Investment signals: STRONG_BUY, BUY, HOLD, AVOID, SELL, FILTERED
- Signal logic based on SIR compartment + transition prob + anomaly score
- Archival support: old files moved to archive/ with timestamp
- CLI: `deploy-model --model model.pkl --sir sir.parquet --data features.parquet --api-dir api/data/`
- Verify-only mode: `deploy-model --api-dir api/data/ --verify-only`
- Created api/data/models/, api/data/predictions/, api/data/archive/ directories

### File List

- `ml/src/export/__init__.py` (created) - Module exports
- `ml/src/export/predictions.py` (created) - LSOA prediction generator
- `ml/src/export/promote.py` (created) - Model promotion and archival
- `ml/src/export/deploy.py` (created) - Deployment orchestrator
- `ml/src/export/cli.py` (created) - CLI entry point
- `ml/src/export/test_predictions.py` (created) - 10 unit tests
- `ml/pyproject.toml` (modified) - Added deploy-model script
- `api/data/models/.gitkeep` (created) - Production models directory
- `api/data/predictions/.gitkeep` (created) - Production predictions directory
- `api/data/archive/.gitkeep` (created) - Archive directory

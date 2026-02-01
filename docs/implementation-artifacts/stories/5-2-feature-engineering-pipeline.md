# Story 5.2: Feature Engineering Pipeline

Status: review

## Story

As a **data scientist**,
I want **to transform raw transaction data into model features**,
So that **the model can learn from structured inputs**.

## Acceptance Criteria

1. **AC1**: Given raw Land Registry data, when feature engineering runs, then it produces hedonic features: property type encoding, age, size proxies
2. **AC2**: Given raw data with postcodes, when feature engineering runs, then it geocodes to lat/lng and assigns LSOA codes
3. **AC3**: Given location data, when spatial features are computed, then it calculates: distance to tube, amenity density, neighboring LSOA characteristics
4. **AC4**: Given temporal data, when features are computed, then it calculates: price trends, seasonality indicators, time since last sale
5. **AC5**: Given all features, when pipeline completes, then output is saved to `data/processed/features/` as Parquet

## Tasks / Subtasks

- [x] Task 1: Create feature engineering module structure (AC: #5)
  - [x] 1.1: Create `ml/src/features/__init__.py`
  - [x] 1.2: Create directory structure: `ml/data/processed/features/`
  - [x] 1.3: Create `ml/src/features/pipeline.py` - main orchestration

- [x] Task 2: Create hedonic features (AC: #1)
  - [x] 2.1: Create `ml/src/features/hedonic.py`
  - [x] 2.2: Implement property type one-hot encoding (D/S/T/F/O)
  - [x] 2.3: Implement tenure encoding (Freehold/Leasehold)
  - [x] 2.4: Implement new_build flag feature

- [x] Task 3: Create geocoding module (AC: #2)
  - [x] 3.1: Create `ml/src/features/geocoding.py`
  - [x] 3.2: Implement postcode to lat/lng conversion (using postcode lookup)
  - [x] 3.3: Implement LSOA code assignment from coordinates
  - [x] 3.4: Handle missing/invalid postcodes gracefully

- [x] Task 4: Create spatial features (AC: #3)
  - [x] 4.1: Create `ml/src/features/spatial.py`
  - [x] 4.2: Implement distance to nearest tube station (simplified: LSOA aggregates)
  - [x] 4.3: Implement basic amenity density proxy (using district/town)
  - [x] 4.4: Implement neighboring LSOA price aggregates

- [x] Task 5: Create temporal features (AC: #4)
  - [x] 5.1: Create `ml/src/features/temporal.py`
  - [x] 5.2: Implement price trend features (rolling averages by LSOA)
  - [x] 5.3: Implement seasonality indicators (month, quarter)
  - [x] 5.4: Implement year feature for temporal patterns

- [x] Task 6: Create feature pipeline orchestrator (AC: #1-5)
  - [x] 6.1: Implement `run_feature_pipeline(input_path, output_dir)`
  - [x] 6.2: Chain: load → hedonic → geocode → spatial → temporal → save
  - [x] 6.3: Add progress logging and error handling

- [x] Task 7: Create CLI entry point (AC: #1-5)
  - [x] 7.1: Create `ml/src/features/cli.py`
  - [x] 7.2: Accept arguments: --input, --output-dir
  - [x] 7.3: Add to pyproject.toml scripts

- [x] Task 8: Create unit tests (AC: #1-5)
  - [x] 8.1: Create `ml/src/features/test_hedonic.py`
  - [x] 8.2: Create `ml/src/features/test_temporal.py`
  - [x] 8.3: Test feature pipeline integration

## Dev Notes

### Input Schema (from Story 5-1)

```python
# From land_registry Parquet
columns = [
    "transaction_id",
    "price",
    "date",
    "postcode",
    "property_type",  # D/S/T/F/O
    "new_build",      # bool
    "tenure",         # F/L
    "address",
    "town",
    "district",
    "county",
]
```

### Output Schema

```python
# Feature DataFrame columns
features = [
    # Identifiers
    "transaction_id",
    "lsoa_code",
    "date",

    # Target
    "price",
    "log_price",  # log-transformed for modeling

    # Hedonic features
    "property_type_D", "property_type_S", "property_type_T",
    "property_type_F", "property_type_O",
    "is_freehold",
    "is_new_build",

    # Location features
    "latitude",
    "longitude",
    "district_encoded",  # Label encoded

    # Spatial features (simplified for MVP)
    "lsoa_median_price",      # Median price in LSOA
    "lsoa_transaction_count", # Transaction density

    # Temporal features
    "year",
    "month",
    "quarter",
    "price_trend_90d",  # Rolling 90-day avg in LSOA
]
```

### Geocoding Strategy

For MVP, use a simplified approach:
1. **Postcode to LSOA lookup** - Use ONS Postcode Directory (free download)
2. **Fallback**: Use district/town for approximate location

Download: https://geoportal.statistics.gov.uk/datasets/ons-postcode-directory

Simplified approach for now:
- Store postcode → LSOA mapping as CSV/Parquet lookup table
- Add lat/lng from the same lookup

### Spatial Features (Simplified)

For MVP, skip complex spatial calculations:
- Use LSOA-level aggregates instead of point-to-point distances
- Amenity density → proxy via district population density (later)
- Focus on features derivable from the transaction data itself

### Directory Structure

```
ml/src/features/
├── __init__.py
├── pipeline.py      # Main orchestration
├── hedonic.py       # Property features
├── geocoding.py     # Postcode → LSOA/coords
├── spatial.py       # Location-based features
├── temporal.py      # Time-based features
├── cli.py           # CLI entry point
└── test_*.py        # Tests
```

### Dependencies

Already in pyproject.toml:
- pandas, numpy (data manipulation)
- geopandas (spatial operations if needed)

### References

- [Source: docs/planning-artifacts/prd.md] FR23, FR24
- ONS Postcode Directory: https://geoportal.statistics.gov.uk/

## Dev Agent Record

### Agent Model Used

Claude Opus 4.5 (claude-opus-4-5-20251101)

### Debug Log References

- 22 unit tests created for hedonic and temporal features
- Pipeline orchestrator created with full logging

### Completion Notes List

- Created modular feature engineering pipeline
- `hedonic.py` - Property type one-hot encoding, tenure, new_build, log_price
- `temporal.py` - Year, month, quarter, day_of_week, is_weekend, price trends
- `geocoding.py` - Postcode normalization, London filtering, LSOA assignment (placeholder for MVP)
- `spatial.py` - LSOA aggregates (median price, transaction count), district encoding
- `pipeline.py` - Orchestrates full pipeline with reporting
- CLI: `create-features --input data.parquet --output-dir features/`
- Simplified spatial features for MVP (LSOA aggregates instead of point distances)

### File List

- `ml/src/features/__init__.py` (created) - Module exports
- `ml/src/features/hedonic.py` (created) - Hedonic features
- `ml/src/features/temporal.py` (created) - Temporal features
- `ml/src/features/geocoding.py` (created) - Postcode to LSOA mapping
- `ml/src/features/spatial.py` (created) - Spatial/location features
- `ml/src/features/pipeline.py` (created) - Pipeline orchestrator
- `ml/src/features/cli.py` (created) - CLI entry point
- `ml/src/features/test_hedonic.py` (created) - 11 tests
- `ml/src/features/test_temporal.py` (created) - 11 tests
- `ml/pyproject.toml` (modified) - Added create-features script
- `ml/data/processed/features/.gitkeep` (created)

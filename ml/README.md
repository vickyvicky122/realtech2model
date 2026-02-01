# realtech2-ml

ML training pipeline for realtech2 property valuation.

## Components

- **Data Ingestion**: Land Registry Price Paid data download and parsing
- **Feature Engineering**: Hedonic, temporal, and spatial features
- **Model Training**: XGBoost + spatial ensemble model
- **SIR Classification**: Market dynamics compartment classification

## CLI Commands

```bash
# Ingest Land Registry data
ingest-land-registry --year 2024 --output-dir data/raw/land_registry/

# Create features from raw data
create-features --input data/raw/land_registry/data.parquet --output-dir data/processed/features/

# Train model
train-model --input data/processed/features/features.parquet --output-dir outputs/
```

## Development

```bash
# Install dependencies
uv sync --dev

# Run tests
uv run pytest
```

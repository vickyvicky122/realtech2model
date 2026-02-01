# Story 5.1: Land Registry Data Ingestion

Status: review

## Story

As an **admin**,
I want **to ingest new Land Registry transaction data**,
So that **the model can be retrained with current market information**.

## Acceptance Criteria

1. **AC1**: Given new Land Registry Price Paid data is available (quarterly CSV), when I run the ingestion script, then new transactions are parsed and stored in the data pipeline
2. **AC2**: Given Land Registry data, when ingested, then it extracts: price, date, postcode, property type, new/old, duration (freehold/leasehold)
3. **AC3**: Given ingested data, when validated, then records with missing critical fields are logged and excluded
4. **AC4**: Given the ingestion process, when complete, then it reports: total records processed, records accepted, records rejected
5. **AC5**: Given the raw data, when stored, then it's saved to `data/raw/land_registry/` with date-stamped filename

## Tasks / Subtasks

- [x] Task 1: Set up ML module structure (AC: #1)
  - [x] 1.1: Create `ml/src/data/__init__.py`
  - [x] 1.2: Create `ml/pyproject.toml` with dependencies (pandas, requests, loguru)
  - [x] 1.3: Create directory structure: `ml/data/raw/land_registry/`

- [x] Task 2: Create Land Registry downloader (AC: #1)
  - [x] 2.1: Create `ml/src/data/land_registry.py` - main ingestion module
  - [x] 2.2: Implement `download_price_paid_data(year, month)` - fetches CSV from gov.uk
  - [x] 2.3: Handle HTTP errors and retries gracefully

- [x] Task 3: Create data parser (AC: #2)
  - [x] 3.1: Implement `parse_price_paid_csv(filepath)` - reads CSV into DataFrame
  - [x] 3.2: Map Land Registry columns to standard schema (price, date, postcode, property_type, new_build, tenure)
  - [x] 3.3: Parse dates and convert types appropriately

- [x] Task 4: Create data validator (AC: #3)
  - [x] 4.1: Implement `validate_records(df)` - checks for required fields
  - [x] 4.2: Log and exclude records with missing: price, postcode, date
  - [x] 4.3: Return valid records and rejection summary

- [x] Task 5: Create ingestion report (AC: #4)
  - [x] 5.1: Implement `IngestionReport` dataclass with counts
  - [x] 5.2: Log summary: total processed, accepted, rejected with reasons

- [x] Task 6: Create storage handler (AC: #5)
  - [x] 6.1: Implement `save_raw_data(df, source_date)` - saves to Parquet
  - [x] 6.2: Use date-stamped filename pattern: `land_registry_YYYYMMDD.parquet`
  - [x] 6.3: Create output directory if not exists

- [x] Task 7: Create CLI entry point (AC: #1-5)
  - [x] 7.1: Create `ml/src/data/cli.py` - command line interface
  - [x] 7.2: Accept arguments: --year, --month, --output-dir
  - [x] 7.3: Orchestrate download → parse → validate → save flow

- [x] Task 8: Create unit tests (AC: #1-5)
  - [x] 8.1: Create `ml/src/data/test_land_registry.py`
  - [x] 8.2: Test CSV parsing with sample data
  - [x] 8.3: Test validation logic
  - [x] 8.4: Test report generation

## Dev Notes

### Land Registry Price Paid Data

**Source:** https://www.gov.uk/government/statistical-data-sets/price-paid-data-downloads

**CSV Format (no headers):**
| Column | Description | Example |
|--------|-------------|---------|
| 0 | Transaction ID | {GUID} |
| 1 | Price | 250000 |
| 2 | Date | 2024-01-15 00:00 |
| 3 | Postcode | SW1A 1AA |
| 4 | Property Type | D/S/T/F/O (Detached/Semi/Terraced/Flat/Other) |
| 5 | Old/New | Y/N |
| 6 | Duration | F/L (Freehold/Leasehold) |
| 7 | PAON | Primary Address |
| 8 | SAON | Secondary Address |
| 9 | Street | |
| 10 | Locality | |
| 11 | Town/City | |
| 12 | District | |
| 13 | County | |
| 14 | PPD Category | A/B (Standard/Additional) |
| 15 | Record Status | A/C/D (Addition/Change/Delete) |

**Download URLs:**
- Complete dataset: `http://prod.publicdata.landregistry.gov.uk.s3-website-eu-west-1.amazonaws.com/pp-complete.csv`
- Monthly updates: `http://prod.publicdata.landregistry.gov.uk.s3-website-eu-west-1.amazonaws.com/pp-monthly-update-new-version.csv`
- Yearly: `http://prod.publicdata.landregistry.gov.uk.s3-website-eu-west-1.amazonaws.com/pp-YYYY.csv`

### Output Schema

```python
@dataclass
class PricePaidRecord:
    transaction_id: str
    price: int
    date: datetime
    postcode: str
    property_type: str  # D/S/T/F/O
    new_build: bool
    tenure: str  # F/L
    address: str  # Combined address
    district: str
    county: str
```

### Directory Structure

```
ml/
├── pyproject.toml
├── src/
│   ├── __init__.py
│   └── data/
│       ├── __init__.py
│       ├── land_registry.py
│       ├── cli.py
│       └── test_land_registry.py
└── data/
    └── raw/
        └── land_registry/
            └── land_registry_20260201.parquet
```

### Dependencies

```toml
[project]
dependencies = [
    "pandas>=2.0",
    "pyarrow>=14.0",  # For Parquet support
    "requests>=2.31",
    "loguru>=0.7",
]
```

### References

- [Source: docs/planning-artifacts/prd.md] FR23: System can ingest new Land Registry transaction data quarterly
- Land Registry documentation: https://www.gov.uk/guidance/about-the-price-paid-data

## Dev Agent Record

### Agent Model Used

Claude Opus 4.5 (claude-opus-4-5-20251101)

### Debug Log References

- 18 unit tests created for land_registry module
- Tests cover: URL generation, CSV parsing, validation, Parquet saving, report generation

### Completion Notes List

- Created complete Land Registry data ingestion pipeline
- `download_price_paid_data()` - Downloads CSV from gov.uk S3 bucket with progress logging
- `parse_price_paid_csv()` - Parses CSV into DataFrame with proper types (dates, booleans)
- `validate_records()` - Validates required fields (price, postcode, date), returns rejection summary
- `save_raw_data()` - Saves to Parquet with date-stamped filename
- `ingest_land_registry_data()` - Complete pipeline orchestration
- CLI with argparse: `ingest-land-registry --year 2024`
- Added requests and loguru dependencies to pyproject.toml

### File List

- `ml/pyproject.toml` (modified) - Added requests, loguru, pytest deps and CLI entry point
- `ml/src/data/__init__.py` (created) - Module exports
- `ml/src/data/land_registry.py` (created) - Main ingestion module (~250 lines)
- `ml/src/data/cli.py` (created) - CLI entry point
- `ml/src/data/test_land_registry.py` (created) - 18 unit tests
- `ml/data/raw/land_registry/.gitkeep` (created) - Preserve directory structure

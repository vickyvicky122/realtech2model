# Story 1.2: Spatial Data Layer with DuckDB

Status: review

## Story

As a **developer**,
I want **a DuckDB client that can query GeoParquet files and validate London coordinates**,
so that **the prediction service can access spatial data efficiently**.

## Acceptance Criteria

1. **AC1**: Given GeoParquet files exist in `api/data/predictions/`, when I call the DuckDB client with a spatial query, then it returns data as a pandas DataFrame.

2. **AC2**: Given coordinates within London bounds (roughly -0.51 to 0.33 lng, 51.28 to 51.69 lat), when I call `validate_london_bounds(lng, lat)`, then it returns True.

3. **AC3**: Given coordinates outside London bounds, when I call `validate_london_bounds(lng, lat)`, then it returns False.

4. **AC4**: Given the API starts, when the DuckDB client initializes, then it loads the spatial extension and connects to GeoParquet files.

## Tasks / Subtasks

- [x] **Task 1: Create DuckDB Client Module** (AC: 1, 4)
  - [x] 1.1: Create `api/src/spatial/__init__.py`
  - [x] 1.2: Create `api/src/spatial/duckdb_client.py` with DuckDBClient class
  - [x] 1.3: Implement `__init__` method that loads spatial extension
  - [x] 1.4: Implement `query()` method that returns pandas DataFrame
  - [x] 1.5: Implement connection pooling/singleton pattern for efficiency
  - [x] 1.6: Add error handling for missing files and invalid queries

- [x] **Task 2: Create London Bounds Validation** (AC: 2, 3)
  - [x] 2.1: Create `api/src/spatial/boundaries.py` with London bounds constants
  - [x] 2.2: Implement `validate_london_bounds(lng, lat)` function
  - [x] 2.3: Use [lng, lat] coordinate order per Architecture spec
  - [x] 2.4: Define LONDON_BOUNDS as tuple: (min_lng, min_lat, max_lng, max_lat)

- [x] **Task 3: Create Spatial Queries Module** (AC: 1)
  - [x] 3.1: Create `api/src/spatial/queries.py` with SQL query templates
  - [x] 3.2: Implement `get_lsoa_by_coordinates(lng, lat)` query
  - [x] 3.3: Implement `get_lsoa_summary(lsoa_code)` query
  - [x] 3.4: Implement `get_all_lsoa_summaries()` query for map tiles

- [x] **Task 4: Create Data Directory Structure** (AC: 1, 4)
  - [x] 4.1: Create `api/data/predictions/` directory with `.gitkeep`
  - [x] 4.2: Create `api/data/models/` directory with `.gitkeep`
  - [x] 4.3: Create sample/mock GeoParquet file for testing

- [x] **Task 5: Add DuckDB Dependencies** (AC: 4)
  - [x] 5.1: Add `duckdb>=1.1.0` to `api/pyproject.toml`
  - [x] 5.2: Add `pandas>=2.2.0` to `api/pyproject.toml`
  - [x] 5.3: Add `pyarrow>=18.0.0` to `api/pyproject.toml` (for GeoParquet support)

- [x] **Task 6: Integration with FastAPI Lifespan** (AC: 4)
  - [x] 6.1: Update `api/src/main.py` to initialize DuckDB client on startup
  - [x] 6.2: Create dependency injection for DuckDB client in routes
  - [x] 6.3: Add health check integration for DuckDB status

- [x] **Task 7: Unit Tests** (AC: 1, 2, 3, 4)
  - [x] 7.1: Create `api/src/spatial/duckdb_client.test.py`
  - [x] 7.2: Create `api/src/spatial/boundaries.test.py`
  - [x] 7.3: Test London bounds validation with edge cases
  - [x] 7.4: Test DuckDB query returns DataFrame
  - [x] 7.5: Test error handling for missing files

## Dev Notes

### CRITICAL: Coordinate Order Convention

**All coordinates use GeoJSON convention: [longitude, latitude]**

```python
# CORRECT - lng first, lat second
point = [-0.1276, 51.5074]  # Central London
validate_london_bounds(-0.1276, 51.5074)

# WRONG - lat first
point = [51.5074, -0.1276]
```

### London Bounds Definition

```python
# api/src/spatial/boundaries.py
LONDON_BOUNDS = {
    "min_lng": -0.51,
    "max_lng": 0.33,
    "min_lat": 51.28,
    "max_lat": 51.69,
}

def validate_london_bounds(lng: float, lat: float) -> bool:
    """Validate coordinates are within London bounds.

    Args:
        lng: Longitude (x-coordinate), -0.51 to 0.33
        lat: Latitude (y-coordinate), 51.28 to 51.69

    Returns:
        True if within London bounds, False otherwise
    """
    return (
        LONDON_BOUNDS["min_lng"] <= lng <= LONDON_BOUNDS["max_lng"]
        and LONDON_BOUNDS["min_lat"] <= lat <= LONDON_BOUNDS["max_lat"]
    )
```

### DuckDB Client Pattern

```python
# api/src/spatial/duckdb_client.py
import duckdb
import pandas as pd
from pathlib import Path
from loguru import logger

class DuckDBClient:
    """Client for querying GeoParquet files with DuckDB."""

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self._conn = duckdb.connect(":memory:")
        self._conn.install_extension("spatial")
        self._conn.load_extension("spatial")
        self._initialized = True
        logger.info("DuckDB client initialized with spatial extension")

    def query(self, sql: str, params: dict = None) -> pd.DataFrame:
        """Execute SQL query and return results as DataFrame."""
        try:
            if params:
                result = self._conn.execute(sql, params)
            else:
                result = self._conn.execute(sql)
            return result.fetchdf()
        except Exception as e:
            logger.error("DuckDB query failed", error=str(e), sql=sql[:100])
            raise
```

### GeoParquet Query Examples

```python
# api/src/spatial/queries.py

def get_lsoa_by_coordinates(client: DuckDBClient, lng: float, lat: float) -> pd.DataFrame:
    """Find LSOA containing the given coordinates."""
    sql = """
    SELECT *
    FROM read_parquet('api/data/predictions/*.parquet')
    WHERE ST_Contains(geometry, ST_Point($lng, $lat))
    LIMIT 1
    """
    return client.query(sql, {"lng": lng, "lat": lat})

def get_lsoa_summary(client: DuckDBClient, lsoa_code: str) -> pd.DataFrame:
    """Get pre-computed summary for an LSOA."""
    sql = """
    SELECT
        lsoa_code,
        predicted_price,
        confidence_interval_lower,
        confidence_interval_upper,
        confidence,
        compartment,
        transition_prob,
        yield_pct,
        anomaly_score,
        signal
    FROM read_parquet('api/data/predictions/*.parquet')
    WHERE lsoa_code = $lsoa_code
    """
    return client.query(sql, {"lsoa_code": lsoa_code})
```

### File Structure After This Story

```
api/
├── src/
│   ├── spatial/                    # NEW: Spatial data layer
│   │   ├── __init__.py
│   │   ├── duckdb_client.py        # DuckDB connection management
│   │   ├── duckdb_client.test.py   # Co-located tests
│   │   ├── boundaries.py           # London bounds validation
│   │   ├── boundaries.test.py      # Co-located tests
│   │   └── queries.py              # SQL query templates
│   ├── main.py                     # Updated: DuckDB init
│   └── ...
├── data/
│   ├── predictions/                # NEW: GeoParquet files
│   │   └── .gitkeep
│   └── models/                     # NEW: ML model files
│       └── .gitkeep
└── pyproject.toml                  # Updated: new dependencies
```

### Dependencies to Add

```toml
# api/pyproject.toml - add to dependencies
dependencies = [
    # ... existing deps ...
    "duckdb>=1.1.0",
    "pandas>=2.2.0",
    "pyarrow>=18.0.0",
]
```

### Integration with FastAPI

```python
# api/src/main.py - add to lifespan
from src.spatial.duckdb_client import DuckDBClient

@asynccontextmanager
async def lifespan(app: FastAPI):
    # ... existing setup ...

    # Initialize DuckDB client
    duckdb_client = DuckDBClient()
    app.state.duckdb = duckdb_client
    logger.info("DuckDB spatial client initialized")

    yield

    # ... cleanup ...
```

### Testing Approach

```python
# api/src/spatial/boundaries.test.py
import pytest
from src.spatial.boundaries import validate_london_bounds, LONDON_BOUNDS

class TestValidateLondonBounds:
    def test_central_london_valid(self):
        # Central London (Big Ben)
        assert validate_london_bounds(-0.1246, 51.5007) is True

    def test_edge_valid_min_bounds(self):
        assert validate_london_bounds(-0.51, 51.28) is True

    def test_edge_valid_max_bounds(self):
        assert validate_london_bounds(0.33, 51.69) is True

    def test_outside_west(self):
        assert validate_london_bounds(-0.52, 51.5) is False

    def test_outside_east(self):
        assert validate_london_bounds(0.34, 51.5) is False

    def test_outside_south(self):
        assert validate_london_bounds(-0.1, 51.27) is False

    def test_outside_north(self):
        assert validate_london_bounds(-0.1, 51.70) is False

    def test_wrong_coordinate_order_detected(self):
        # If someone passes lat, lng instead of lng, lat
        # Latitude 51.5 as longitude would be > 0.33 (outside bounds)
        assert validate_london_bounds(51.5, -0.1) is False
```

### Architecture Compliance

| Requirement | Implementation |
|-------------|----------------|
| Spatial query engine: DuckDB | `duckdb_client.py` with in-memory connection |
| Spatial data format: GeoParquet | `api/data/predictions/*.parquet` |
| Coordinate order: [lng, lat] | Enforced in all functions |
| Python naming: snake_case | All functions and variables |
| Tests: co-located | `*.test.py` next to source files |
| Logging: Loguru with context | All operations logged |

### Previous Story Learnings (from 1.1)

1. **Manual structure creation works** - fastapi_template TTY issues bypassed by creating files manually
2. **Docker not available in dev environment** - Integration tests may need to be deferred
3. **Follow Architecture spec exactly** - Coordinate order, naming conventions, file locations

### References

- [Source: docs/planning-artifacts/architecture.md#Data Architecture]
- [Source: docs/planning-artifacts/architecture.md#Coordinate Standards]
- [Source: docs/planning-artifacts/architecture.md#Project Structure]
- [Source: docs/planning-artifacts/epics.md#Story 1.2]

## Dev Agent Record

### Agent Model Used

Claude Opus 4.5 (claude-opus-4-5-20251101)

### Debug Log References

- All tasks completed without blocking issues
- DuckDB spatial extension loads correctly in-memory

### Completion Notes List

1. **Task 1 Complete**: Created DuckDBClient with singleton pattern, spatial extension loading, query() method returning DataFrames, and comprehensive error handling with Loguru logging
2. **Task 2 Complete**: Created boundaries.py with LONDON_BOUNDS NamedTuple, validate_london_bounds() function using [lng, lat] order, and get_london_center() helper
3. **Task 3 Complete**: Created queries.py with get_lsoa_by_coordinates(), get_lsoa_summary(), get_all_lsoa_summaries(), and get_lsoa_count() functions
4. **Task 4 Complete**: Created api/data/predictions/ and api/data/models/ directories with .gitkeep files, plus test_data.py for generating mock parquet data
5. **Task 5 Complete**: Added duckdb>=1.1.0, pandas>=2.2.0, pyarrow>=18.0.0 to api/pyproject.toml
6. **Task 6 Complete**: Updated main.py with DuckDB initialization in lifespan, get_duckdb() dependency function, and health check integration
7. **Task 7 Complete**: Created comprehensive test suites for boundaries (17 tests) and duckdb_client (18 tests) covering all acceptance criteria

### File List

**Created:**
- `api/src/spatial/__init__.py`
- `api/src/spatial/duckdb_client.py`
- `api/src/spatial/duckdb_client.test.py`
- `api/src/spatial/boundaries.py`
- `api/src/spatial/boundaries.test.py`
- `api/src/spatial/queries.py`
- `api/src/spatial/test_data.py`
- `api/data/predictions/.gitkeep`
- `api/data/models/.gitkeep`

**Modified:**
- `api/pyproject.toml` (added duckdb, pandas, pyarrow dependencies)
- `api/src/main.py` (DuckDB initialization, health check integration)

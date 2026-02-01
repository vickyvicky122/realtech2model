# Story 3.5: Map Tiles Endpoint

Status: review

## Story

As a **frontend developer**,
I want **a /map/tiles endpoint that serves LSOA prediction data as GeoJSON**,
So that **the map can color LSOAs by market heat**.

## Acceptance Criteria

1. **AC1**: Given the API is running, when I GET `/map/tiles`, then I receive a GeoJSON FeatureCollection with all LSOA summaries
2. **AC2**: Given the GeoJSON response, when parsed by the frontend, then each feature has properties: `lsoa_code`, `market_heat`, `predicted_price`, `signal`
3. **AC3**: Given the endpoint, when data is requested, then response is valid GeoJSON per NFR14
4. **AC4**: Given the endpoint, when caching is configured, then response is cached in Redis with quarterly TTL
5. **AC5**: Given a valid request, when served, then response returns within reasonable time for ~5,000 LSOA features

## Tasks / Subtasks

- [x] Task 1: Create map tile Pydantic schemas (AC: #2, #3)
  - [x] 1.1: Create `api/src/models/map_schemas.py` - MapTileFeature, MapTileProperties, MapTileResponse schemas
  - [x] 1.2: Define GeoJSON-compliant FeatureCollection structure
  - [x] 1.3: Include validation for required properties (lsoa_code, market_heat, predicted_price, signal)

- [x] Task 2: Create map tile service (AC: #1, #2, #5)
  - [x] 2.1: Create `api/src/services/map_tile_service.py` - service to aggregate LSOA data for tiles
  - [x] 2.2: Query DuckDB for all LSOA summaries (lsoa_code, market_heat, predicted_price, signal)
  - [x] 2.3: Transform data into GeoJSON FeatureCollection format
  - [x] 2.4: Return lightweight data (no geometry - geometry is in Mapbox tileset)

- [x] Task 3: Implement Redis caching for map tiles (AC: #4)
  - [x] 3.1: Caching implemented in MapTileService (not separate cache_service)
  - [x] 3.2: Configure quarterly TTL (90 days) for cached tile data
  - [x] 3.3: Implement cache invalidation strategy for data refresh

- [x] Task 4: Create /map/tiles endpoint (AC: #1, #3, #5)
  - [x] 4.1: Create `api/src/api/map_router.py` - define GET /map/tiles route
  - [x] 4.2: Return GeoJSON FeatureCollection with proper Content-Type header
  - [x] 4.3: Implement cache-first strategy (check Redis, fallback to DuckDB)
  - [x] 4.4: Add appropriate response headers (Cache-Control, ETag if needed)

- [x] Task 5: Register router and add integration (AC: #1)
  - [x] 5.1: Register map_router in `api/src/api/routes.py`
  - [x] 5.2: Ensure router is included in main FastAPI app
  - [x] 5.3: Add OpenAPI documentation with example response

- [x] Task 6: Create unit and integration tests (AC: #1-5)
  - [x] 6.1: Create `api/src/api/map_router.test.py` - endpoint tests
  - [x] 6.2: Create `api/src/services/map_tile_service.test.py` - service tests
  - [x] 6.3: Test GeoJSON structure validation
  - [x] 6.4: Test caching behavior (cache hit/miss scenarios)
  - [x] 6.5: Test response format and Content-Type header

## Dev Notes

### Previous Story Implementation (Epic 2)

**From Story 2.4 (LSOA Summary Endpoint):**
- LSOA router exists at `api/src/api/lsoa_router.py`
- LsoaService exists at `api/src/services/lsoa_service.py`
- Pydantic schemas in `api/src/models/schemas.py`
- DuckDB client pattern established in `api/src/spatial/duckdb_client.py`
- Redis cache service at `api/src/services/cache_service.py`

**Key existing files:**
- `api/src/api/routes.py` - Router registration
- `api/src/models/schemas.py` - Existing Pydantic models (extend for map tiles)
- `api/src/services/cache_service.py` - Redis caching (extend for map tiles)
- `api/src/spatial/duckdb_client.py` - GeoParquet queries
- `api/src/core/config.py` - Settings and environment variables

### Frontend Consumer (Story 3.3)

**From Story 3.3 (Market Heat Coloring):**
The frontend expects this response structure:
```typescript
// Expected by web/src/features/map/hooks/useMarketHeatData.ts
interface MarketHeatResponse {
  type: 'FeatureCollection';
  features: Array<{
    type: 'Feature';
    properties: {
      lsoa_code: string;
      market_heat: number;      // -100 to +100 (negative = opportunity, positive = hot)
      predicted_price: number;
      signal: 'STRONG_BUY' | 'BUY' | 'HOLD' | 'AVOID' | 'SELL' | 'FILTERED';
    };
    geometry: null;  // Geometry in tileset, only properties needed here
  }>;
}
```

### Technical Requirements

**GeoJSON Response Schema:**
```python
# api/src/models/map_schemas.py
from pydantic import BaseModel
from typing import Literal, Optional
from enum import Enum

class InvestmentSignal(str, Enum):
    STRONG_BUY = "STRONG_BUY"
    BUY = "BUY"
    HOLD = "HOLD"
    AVOID = "AVOID"
    SELL = "SELL"
    FILTERED = "FILTERED"

class MapTileProperties(BaseModel):
    lsoa_code: str
    market_heat: float          # -100 to +100
    predicted_price: float
    signal: InvestmentSignal

class MapTileFeature(BaseModel):
    type: Literal["Feature"] = "Feature"
    properties: MapTileProperties
    geometry: None = None       # No geometry - it's in the Mapbox tileset

class MapTileResponse(BaseModel):
    type: Literal["FeatureCollection"] = "FeatureCollection"
    features: list[MapTileFeature]

    model_config = {
        "json_schema_extra": {
            "example": {
                "type": "FeatureCollection",
                "features": [
                    {
                        "type": "Feature",
                        "properties": {
                            "lsoa_code": "E01000001",
                            "market_heat": 25.5,
                            "predicted_price": 450000,
                            "signal": "HOLD"
                        },
                        "geometry": None
                    }
                ]
            }
        }
    }
```

**Map Tile Service Pattern:**
```python
# api/src/services/map_tile_service.py
from api.src.spatial.duckdb_client import DuckDBClient
from api.src.services.cache_service import CacheService
from api.src.models.map_schemas import MapTileResponse, MapTileFeature, MapTileProperties

CACHE_KEY = "map:tiles:all"
CACHE_TTL_SECONDS = 90 * 24 * 60 * 60  # 90 days (quarterly)

class MapTileService:
    def __init__(self, duckdb: DuckDBClient, cache: CacheService):
        self.duckdb = duckdb
        self.cache = cache

    async def get_all_tiles(self) -> MapTileResponse:
        # Try cache first
        cached = await self.cache.get(CACHE_KEY)
        if cached:
            return MapTileResponse.model_validate_json(cached)

        # Query DuckDB for all LSOA summaries
        df = await self.duckdb.query("""
            SELECT
                lsoa_code,
                market_heat,
                predicted_price,
                signal
            FROM predictions
        """)

        features = [
            MapTileFeature(
                properties=MapTileProperties(
                    lsoa_code=row.lsoa_code,
                    market_heat=row.market_heat,
                    predicted_price=row.predicted_price,
                    signal=row.signal
                )
            )
            for row in df.itertuples()
        ]

        response = MapTileResponse(features=features)

        # Cache the result
        await self.cache.set(
            CACHE_KEY,
            response.model_dump_json(),
            ttl=CACHE_TTL_SECONDS
        )

        return response
```

**Router Pattern:**
```python
# api/src/api/map_router.py
from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from api.src.services.map_tile_service import MapTileService
from api.src.models.map_schemas import MapTileResponse

router = APIRouter(prefix="/map", tags=["map"])

@router.get(
    "/tiles",
    response_model=MapTileResponse,
    summary="Get all LSOA market heat data",
    description="Returns GeoJSON FeatureCollection with market heat for all LSOAs",
)
async def get_map_tiles(
    service: MapTileService = Depends(get_map_tile_service)
) -> MapTileResponse:
    """
    Returns lightweight LSOA data for map coloring.

    - **lsoa_code**: LSOA identifier for client-side join with tileset
    - **market_heat**: -100 to +100 (negative = opportunity, positive = hot)
    - **predicted_price**: Predicted property price for the LSOA
    - **signal**: Investment recommendation (STRONG_BUY, BUY, HOLD, AVOID, SELL, FILTERED)

    Response is cached with quarterly TTL. Geometry is NOT included
    as LSOA boundaries are served via Mapbox vector tiles.
    """
    return await service.get_all_tiles()
```

### Architecture Compliance

- **Location**: `api/src/api/map_router.py` [Source: docs/planning-artifacts/architecture.md#Project-Structure]
- **Service**: `api/src/services/map_tile_service.py`
- **Schemas**: `api/src/models/map_schemas.py`
- **Test Location**: Co-located with source files (`map_router.test.py`, `map_tile_service.test.py`)
- **Naming**: snake_case for Python, snake_case for API JSON fields [Source: docs/planning-artifacts/architecture.md#Naming-Patterns]
- **Error Format**: Follow standard error response schema [Source: docs/planning-artifacts/architecture.md#API-Communication-Patterns]
- **Caching**: Redis with TTL-based strategy [Source: docs/planning-artifacts/architecture.md#Caching-Strategy]

### Data Flow

```
1. Frontend calls GET /map/tiles
2. map_router.get_map_tiles() invokes MapTileService
3. MapTileService checks Redis cache
   - Cache HIT: Return cached GeoJSON
   - Cache MISS: Query DuckDB for all LSOA data
4. Transform DataFrame to GeoJSON FeatureCollection
5. Cache result with 90-day TTL
6. Return GeoJSON response

Data refresh:
- When new predictions are exported (quarterly), invalidate cache
- Next request rebuilds cache from fresh DuckDB data
```

### Performance Considerations

- **Response Size**: ~5,000 LSOAs × ~4 properties ≈ 200-500KB JSON
- **Cache Strategy**: Pre-warm on startup OR lazy load on first request
- **Compression**: Enable gzip compression for responses
- **No Geometry**: Geometry is in Mapbox tileset; only properties returned here
- **Redis Memory**: ~1MB for cached response (acceptable)

### GeoJSON Validation

Per NFR14 (Valid GeoJSON for spatial responses):
- `type` must be `"FeatureCollection"`
- `features` must be an array
- Each feature must have `type: "Feature"` and `properties`
- `geometry` can be `null` when geometry is served separately

### Dependencies

**Existing:**
- `api/src/spatial/duckdb_client.py` - DuckDB queries
- `api/src/services/cache_service.py` - Redis caching
- `api/src/core/config.py` - Configuration

**New:**
- `api/src/models/map_schemas.py` - Pydantic schemas for map tiles
- `api/src/services/map_tile_service.py` - Map tile aggregation service
- `api/src/api/map_router.py` - FastAPI router

### References

- [Source: docs/planning-artifacts/prd.md#Functional-Requirements] FR19
- [Source: docs/planning-artifacts/prd.md#NonFunctional-Requirements] NFR14 (Valid GeoJSON)
- [Source: docs/planning-artifacts/architecture.md#Data-Architecture] Redis caching, DuckDB queries
- [Source: docs/planning-artifacts/architecture.md#API-Boundaries] /map/tiles boundary
- [Source: docs/planning-artifacts/epics.md#Story-3.5] Full acceptance criteria
- GeoJSON Specification: https://datatracker.ietf.org/doc/html/rfc7946
- FastAPI Response Models: https://fastapi.tiangolo.com/tutorial/response-model/

## Dev Agent Record

### Agent Model Used

Claude Opus 4.5 (claude-opus-4-5-20251101)

### Debug Log References

- All source files pass Python syntax validation
- Test files pass Python syntax validation
- Router registered in api/src/api/routes.py

### Completion Notes List

- Created MapTileProperties, MapTileFeature, MapTileResponse Pydantic schemas in map_schemas.py
- Created MapTileService with Redis caching (90-day TTL) and DuckDB query
- Added get_map_tile_data query function to spatial/queries.py (derives market_heat from anomaly_score if not present)
- Created /map/tiles endpoint returning GeoJSON FeatureCollection
- Implemented cache-first strategy with graceful fallback when Redis unavailable
- Service validates signal values and clamps market_heat to [-100, +100] range
- Added cache invalidation method for quarterly data refresh
- Router includes OpenAPI documentation with summary, description, and tags
- 45+ test cases covering service logic, caching, GeoJSON compliance, and error handling

### File List

- `api/src/models/map_schemas.py` (created)
- `api/src/services/map_tile_service.py` (created)
- `api/src/api/map_router.py` (created)
- `api/src/api/routes.py` (modified - added map_router import and include)
- `api/src/spatial/queries.py` (modified - added get_map_tile_data function)
- `api/src/services/map_tile_service.test.py` (created - 26 tests)
- `api/src/api/map_router.test.py` (created - 19 tests)


---
stepsCompleted: [1, 2, 3, 4, 5, 6, 7, 8]
inputDocuments:
  - docs/planning-artifacts/prd.md
  - docs/brainstorming/brainstorming-session-2026-01-31.md
workflowType: 'architecture'
project_name: 'realtech2'
user_name: 'winner'
date: '2026-02-01'
lastStep: 8
status: 'complete'
completedAt: '2026-02-01'
---

# Architecture Decision Document

_This document builds collaboratively through step-by-step discovery. Sections are appended as we work through each architectural decision together._

## Project Context Analysis

### Requirements Overview

**Functional Requirements (30 total):**
- Property Valuation (FR1-5): Core prediction engine with RCK+XGBoost ensemble, confidence intervals from kriging variance
- Market Analysis (FR6-11): SIR compartment classification, transition probabilities, yield calculations, investment signal generation
- Map Visualization (FR12-16): Interactive London map at LSOA granularity with market heat coloring
- API Access (FR17-22): RESTful endpoints for predictions, LSOA summaries, map tiles, health checks
- Data Management (FR23-26): Quarterly Land Registry ingestion, model retraining, validation pipeline
- Transparency (FR27-30): Methodology disclosure, confidence display, disclaimers

**Non-Functional Requirements (20 total):**
- Performance: /predict <2s, /lsoa <500ms, map load <5s
- Data Quality: MAE <£50k, 80% prediction interval coverage, >10% baseline improvement
- Security: IP-based rate limiting (100 req/min), HTTPS only, no PII storage
- Accessibility: Best-effort WCAG (keyboard nav, contrast, basic screen reader)

**Scale & Complexity:**
- Primary domain: Full-stack (SPA + Python API + ML pipeline)
- Complexity level: High
- Estimated architectural components: 8-10 major components

### Technical Constraints & Dependencies

| Constraint | Source | Impact |
|------------|--------|--------|
| Solo developer | Resource | Must prioritize automation, simplicity |
| Quarterly data refresh | Land Registry release cycle | Batch-oriented, not real-time |
| Python ML stack | Model training requirements | Backend language locked to Python |
| London-only coverage | MVP scope | ~5,000 LSOAs, bounded spatial extent |
| No user authentication | PRD decision | Eliminates auth complexity, enables public API |
| Pre-computed + on-demand | Performance requirements | Dual data flow architecture |

**External Dependencies:**
- Land Registry Price Paid Data (primary, quarterly)
- ScanSan API (amenities, market data, growth metrics)
- Bank of England API (base rates, macro indicators)
- OpenStreetMap (amenity density calculations)

### Cross-Cutting Concerns Identified

1. **Model Lifecycle Management**: Training, validation, staging, production promotion
2. **Spatial Consistency**: Coordinate systems, LSOA boundary versions, PostGIS SRIDs
3. **Uncertainty Propagation**: Kriging variance → confidence intervals → UI display
4. **Graceful Degradation**: Handling low-data regions, API failures, missing features
5. **Observability**: Model accuracy monitoring, API latency tracking, error rates

## Starter Template Evaluation

### Primary Technology Domain

**Full-stack (SPA + Python API + ML Pipeline)** based on project requirements analysis.

Separate frontend and backend repositories/directories recommended for:
- Independent deployment cycles
- Clear separation of ML pipeline from API serving
- Flexibility in scaling each component

### Starter Options Considered

| Option | Type | Pros | Cons |
|--------|------|------|------|
| Buuntu/fastapi-react | Monorepo | Pre-wired, Docker ready | Less flexible, dated React setup |
| fastapi_template + Vite | Separate | Highly configurable, current tooling | Requires Docker Compose setup |
| Official FastAPI Template | Full-stack | Official support | Heavier than needed for MVP |

### Selected Approach: Separate Starters

**Backend: fastapi_template v6.0.0**
**Frontend: Vite + React + TypeScript**

**Rationale:**
1. fastapi_template offers fine-grained control over ORM/DB configuration (needed for PostGIS)
2. Vite provides fastest development experience with current React best practices
3. Separation allows independent iteration on ML pipeline vs frontend
4. Docker Compose will unify deployment

### Backend Initialization

**Command:**
```bash
pip install fastapi_template
python3 -m fastapi_template \
  --name realtech2-api \
  --db postgresql \
  --orm sqlalchemy \
  --migrations \
  --redis \
  --dummy \
  --routers \
  --ci github \
  --prometheus \
  --loguru \
  --traefik
```

**Architectural Decisions Provided:**
- **Language & Runtime:** Python 3.11+, async FastAPI
- **ORM:** SQLAlchemy 2.0 with async support
- **Database:** PostgreSQL (will extend to PostGIS)
- **Migrations:** Alembic for schema versioning
- **Caching:** Redis for prediction caching
- **CI/CD:** GitHub Actions workflow
- **Observability:** Prometheus metrics, Loguru logging
- **Deployment:** Docker with Traefik labels

### Frontend Initialization

**Commands:**
```bash
npm create vite@latest realtech2-web -- --template react-ts
cd realtech2-web
npm install tailwindcss @tailwindcss/vite
npm install react-map-gl mapbox-gl
npm install @types/mapbox-gl
```

**vite.config.ts:**
```typescript
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";

export default defineConfig({
  plugins: [react(), tailwindcss()],
});
```

**Architectural Decisions Provided:**
- **Language:** TypeScript (strict mode)
- **Build Tool:** Vite 6.x with esbuild/Rollup
- **Styling:** TailwindCSS 4.x (Vite plugin, no PostCSS config)
- **Map Library:** react-map-gl v8.0 + mapbox-gl v3.18.0
- **Testing:** Vitest (add separately)

### Project Structure

```
realtech2/
├── api/                    # FastAPI backend
│   ├── src/
│   │   ├── api/           # Route handlers
│   │   ├── core/          # Config, security
│   │   ├── models/        # SQLAlchemy models
│   │   ├── services/      # Business logic
│   │   └── ml/            # Model loading, prediction
│   ├── tests/
│   ├── alembic/           # Migrations
│   ├── Dockerfile
│   └── pyproject.toml
├── web/                    # React frontend
│   ├── src/
│   │   ├── components/    # React components
│   │   ├── hooks/         # Custom hooks
│   │   ├── services/      # API client
│   │   └── types/         # TypeScript types
│   ├── Dockerfile
│   └── package.json
├── ml/                     # Model training (separate from API)
│   ├── notebooks/
│   ├── src/
│   └── pyproject.toml
├── docker-compose.yml      # Development orchestration
├── docker-compose.prod.yml # Production orchestration
└── README.md
```

### Key Version Pins (as of 2026-02-01)

| Package | Version | Notes |
|---------|---------|-------|
| fastapi | 0.115+ | Latest stable |
| sqlalchemy | 2.0+ | Async support required |
| mapbox-gl | 3.18.0 | Released 2026-01-30 |
| react-map-gl | 8.x | vis.gl maintained |
| tailwindcss | 4.x | New Vite plugin |
| vite | 6.x | Latest |

**Note:** Project initialization using these commands should be the first implementation story.

## Core Architectural Decisions

### Decision Priority Analysis

**Critical Decisions (Block Implementation):**
- Spatial data format: GeoParquet
- Spatial query engine: DuckDB
- ML model storage: Pickle/Joblib with version-tagged filenames
- Map tile strategy: Mapbox vector tiles

**Important Decisions (Shape Architecture):**
- Caching strategy: Redis pre-warm + request caching
- Error response format: Simple JSON with error codes
- State management: React Query (TanStack Query)
- API versioning: None (MVP)

**Deferred Decisions (Post-MVP):**
- Cloud hosting strategy
- API versioning scheme
- CDN configuration
- Horizontal scaling approach

### Data Architecture

| Decision | Choice | Rationale |
|----------|--------|-----------|
| Spatial data format | GeoParquet | Lightweight, excellent for batch ML pipeline, columnar analytics |
| Spatial query engine | DuckDB | Native GeoParquet support, fast spatial queries, in-process |
| Relational database | PostgreSQL | Available for future relational needs, standard tooling |
| ML model storage | Pickle/Joblib (versioned) | Simple, standard for sklearn/XGBoost, version-tagged filenames |
| Caching layer | Redis | Pre-warm LSOA data, cache predictions with TTL |

**Data Flow Architecture:**
```
Training Pipeline:
Land Registry → ML Pipeline → GeoParquet files → DuckDB (query)
                    ↓
              Pickle models → Model files (versioned)

Serving Pipeline:
Request → FastAPI → DuckDB (spatial) → Response
              ↓          ↓
           Redis ←── Cache layer
```

**Caching Strategy:**
| Data Type | Strategy | TTL |
|-----------|----------|-----|
| LSOA summaries | Pre-warm on startup | Until quarterly refresh |
| /predict results | Cache by hash(lat,lon,features) | 24 hours |
| Map tile data | Mapbox-hosted vector tiles | N/A (external) |

### Authentication & Security

| Decision | Choice | Rationale |
|----------|--------|-----------|
| Authentication | None | Public API per PRD |
| Rate limiting | 100 req/min per IP | FastAPI middleware, Redis counter |
| HTTPS | Not required | Localhost-only MVP |

### API & Communication Patterns

| Decision | Choice | Rationale |
|----------|--------|-----------|
| API style | REST (FastAPI) | Standard, auto-generated OpenAPI docs |
| Error format | Simple JSON | `{"error": "...", "code": "...", "details": {...}}` |
| Versioning | None | MVP simplicity, breaking changes via changelog |
| Documentation | Auto-generated OpenAPI/Swagger | FastAPI built-in |

**Error Response Schema:**
```json
{
  "error": "Human-readable message",
  "code": "MACHINE_READABLE_CODE",
  "details": {
    "field": "specific validation info"
  }
}
```

**Standard Error Codes:**
| Code | HTTP Status | Meaning |
|------|-------------|---------|
| INVALID_COORDINATES | 400 | Lat/lon out of London bounds |
| LSOA_NOT_FOUND | 404 | Unknown LSOA code |
| LOW_CONFIDENCE | 200 | Prediction returned but confidence < threshold |
| RATE_LIMITED | 429 | Too many requests |
| INTERNAL_ERROR | 500 | Server error |

### Frontend Architecture

| Decision | Choice | Rationale |
|----------|--------|-----------|
| State management | React Query (TanStack Query) | Server state caching, loading states, error handling |
| Map data loading | Mapbox vector tiles | Best performance for 5K LSOA polygons |
| Styling | TailwindCSS 4.x | Already decided in starter |
| Type safety | TypeScript strict | Already decided in starter |

**Frontend Data Flow:**
```
Map Component
     ↓
Mapbox Vector Tiles ← LSOA boundaries (hosted on Mapbox)
     +
React Query ← Prediction data JSON (from API)
     ↓
Client-side join (LSOA code as key)
     ↓
Dynamic styling based on predictions
```

### Infrastructure & Deployment

| Decision | Choice | Rationale |
|----------|--------|-----------|
| Target environment | Localhost only | MVP focused on model validation |
| Orchestration | Docker Compose | Unified local development |
| Reverse proxy | None (removed Traefik) | Not needed for localhost |
| CI/CD | GitHub Actions | Code quality checks, not deployment |

**Docker Compose Services (MVP):**
```yaml
services:
  api:        # FastAPI backend
  web:        # React frontend (dev server)
  postgres:   # PostgreSQL (available if needed)
  redis:      # Caching layer
  # duckdb:   # Not a service - embedded in API
```

### Decision Impact Analysis

**Implementation Sequence:**
1. Project scaffolding (starters)
2. GeoParquet + DuckDB spatial layer
3. ML model loading (Pickle/Joblib)
4. FastAPI endpoints with Redis caching
5. React Query data fetching
6. Mapbox vector tile integration

**Cross-Component Dependencies:**
- DuckDB embedded in API process (no separate service)
- Redis required before API can serve cached responses
- Mapbox tileset must be uploaded before frontend map works
- Model files must exist before /predict endpoint works

## Implementation Patterns & Consistency Rules

### Pattern Categories Defined

**Critical Conflict Points Addressed:** 8 areas where AI agents could make different choices

### Naming Patterns

**Python Backend (PEP 8):**
| Element | Convention | Example |
|---------|------------|---------|
| Variables | snake_case | `lsoa_code`, `predicted_price` |
| Functions | snake_case | `get_prediction()`, `load_model()` |
| Classes | PascalCase | `LsoaService`, `PredictionResult` |
| Files | snake_case | `lsoa_service.py`, `prediction_router.py` |
| Constants | UPPER_SNAKE | `MAX_BATCH_SIZE`, `LONDON_BOUNDS` |

**TypeScript Frontend (React Standard):**
| Element | Convention | Example |
|---------|------------|---------|
| Variables | camelCase | `lsoaCode`, `predictedPrice` |
| Functions | camelCase | `getPrediction()`, `formatCurrency()` |
| Components | PascalCase | `LsoaPanel`, `MapContainer` |
| Files | PascalCase.tsx | `LsoaPanel.tsx`, `MapContainer.tsx` |
| Hooks | useCamelCase | `useLsoaData()`, `usePrediction()` |
| Types/Interfaces | PascalCase | `LsoaData`, `PredictionResponse` |

**API JSON Fields:**
| Context | Convention | Example |
|---------|------------|---------|
| Request body | snake_case | `{"lsoa_code": "E01000001"}` |
| Response body | snake_case | `{"predicted_price": 450000}` |
| Query params | snake_case | `?lsoa_code=E01000001` |
| Headers | Kebab-Case | `X-Request-Id` |

### Coordinate Standards

**All spatial data uses GeoJSON convention: [longitude, latitude]**

```python
# Python - CORRECT
point = [-0.1276, 51.5074]  # London

# Python - WRONG
point = [51.5074, -0.1276]  # lat/lng order
point = {"lat": 51.5074, "lng": -0.1276}  # object format
```

```typescript
// TypeScript - CORRECT
const point: [number, number] = [-0.1276, 51.5074];

// TypeScript - WRONG
const point = { lat: 51.5074, lng: -0.1276 };
```

**Coordinate Type Definition:**
```typescript
// types/geo.ts
type LngLat = [longitude: number, latitude: number];
type BBox = [minLng: number, minLat: number, maxLng: number, maxLat: number];
```

### Structure Patterns

**Test Location: Co-located**
```
api/
├── src/
│   ├── services/
│   │   ├── lsoa_service.py
│   │   └── lsoa_service.test.py    # Co-located
│   └── api/
│       ├── predict_router.py
│       └── predict_router.test.py  # Co-located

web/
├── src/
│   ├── features/
│   │   └── map/
│   │       ├── LsoaPanel.tsx
│   │       └── LsoaPanel.test.tsx  # Co-located
```

**Frontend Organization: By Feature**
```
web/src/
├── features/
│   ├── map/                    # Map feature
│   │   ├── MapContainer.tsx
│   │   ├── LsoaLayer.tsx
│   │   ├── hooks/
│   │   │   └── useMapState.ts
│   │   └── types.ts
│   ├── prediction/             # Prediction feature
│   │   ├── PredictionPanel.tsx
│   │   ├── SignalBadge.tsx
│   │   └── hooks/
│   │       └── usePrediction.ts
│   └── lsoa/                   # LSOA detail feature
│       ├── LsoaDetail.tsx
│       └── LsoaMetrics.tsx
├── components/                 # Shared components
│   ├── Button.tsx
│   ├── Spinner.tsx
│   └── ErrorFallback.tsx
├── hooks/                      # Shared hooks
│   └── useApi.ts
├── services/                   # API client
│   └── api.ts
└── types/                      # Shared types
    ├── api.ts
    └── geo.ts
```

### Format Patterns

**API Response Format:**
```json
// Success response - direct data, no wrapper
{
  "lsoa_code": "E01000001",
  "predicted_price": 450000,
  "confidence": 0.82,
  "signal": "BUY"
}

// Error response - consistent structure
{
  "error": "LSOA not found",
  "code": "LSOA_NOT_FOUND",
  "details": {
    "lsoa_code": "invalid_code"
  }
}
```

**Prediction Response Schema:**
```python
# Python Pydantic model
class PredictionResponse(BaseModel):
    lsoa_code: str
    predicted_price: float
    confidence_interval: tuple[float, float]
    confidence: float
    compartment: Literal["S", "I", "R"]
    transition_prob: float
    signal: Literal["STRONG_BUY", "BUY", "HOLD", "AVOID", "SELL", "FILTERED"]
    signal_reason: str
    yield_pct: float
    anomaly_score: float
```

### Process Patterns

**Loading & Error States: Suspense + ErrorBoundary**
```typescript
// App-level setup
<ErrorBoundary fallback={<ErrorFallback />}>
  <Suspense fallback={<MapSkeleton />}>
    <MapContainer />
  </Suspense>
</ErrorBoundary>

// Feature-level queries use suspense: true
const { data } = useSuspenseQuery({
  queryKey: ['lsoa', lsoaCode],
  queryFn: () => api.getLsoa(lsoaCode),
});
```

**Error Boundary Component:**
```typescript
// components/ErrorFallback.tsx
interface ErrorFallbackProps {
  error: Error;
  resetErrorBoundary: () => void;
}

function ErrorFallback({ error, resetErrorBoundary }: ErrorFallbackProps) {
  return (
    <div role="alert" className="p-4 bg-red-50 border border-red-200 rounded">
      <p className="text-red-800">{error.message}</p>
      <button onClick={resetErrorBoundary}>Try again</button>
    </div>
  );
}
```

**Backend Logging: Environment-based Format**
```python
# core/logging.py
import os
from loguru import logger

LOG_FORMAT = os.getenv("LOG_FORMAT", "human")

if LOG_FORMAT == "json":
    logger.configure(
        handlers=[{"sink": sys.stdout, "serialize": True}]
    )
else:
    logger.configure(
        handlers=[{
            "sink": sys.stdout,
            "format": "{time:YYYY-MM-DD HH:mm:ss} | {level} | {message}",
        }]
    )
```

**Logging Context Pattern:**
```python
# Always include relevant context
logger.info("Prediction requested", lsoa_code=lsoa_code, lat=lat, lng=lng)
logger.warning("Low confidence prediction", lsoa_code=lsoa_code, confidence=0.45)
logger.error("Model loading failed", model_version=version, error=str(e))
```

### Enforcement Guidelines

**All AI Agents MUST:**
1. Follow PEP 8 naming in Python, React standard naming in TypeScript
2. Use snake_case for all API JSON fields
3. Use [lng, lat] order for all coordinates
4. Place tests co-located with source files
5. Organize React components by feature
6. Use Suspense + ErrorBoundary for loading/error states
7. Include context in all log statements

**Pattern Enforcement:**
- CI linting will catch naming violations (ruff for Python, ESLint for TypeScript)
- Type checking will catch coordinate format mismatches
- Code review should verify feature organization

### Anti-Patterns to Avoid

```python
# WRONG - camelCase in Python
def getPrediction(lsoaCode):  # Should be get_prediction(lsoa_code)
    pass

# WRONG - lat/lng order
point = [51.5074, -0.1276]  # Should be [-0.1276, 51.5074]

# WRONG - unstructured logging
print(f"Error: {e}")  # Should use logger with context
```

```typescript
// WRONG - snake_case in TypeScript
const lsoa_code = data.lsoa_code;  // Variable should be lsoaCode

// WRONG - component-level loading handling with Suspense available
if (isLoading) return <Spinner />;  // Use Suspense instead

// WRONG - by-type organization
// src/components/LsoaPanel.tsx  // Should be src/features/lsoa/LsoaPanel.tsx
```

## Project Structure & Boundaries

### Complete Project Directory Structure

```
realtech2/
├── README.md
├── docker-compose.yml
├── docker-compose.override.yml      # Local dev overrides
├── .gitignore
├── .env.example
├── .github/
│   └── workflows/
│       ├── api-ci.yml               # Python linting, tests
│       └── web-ci.yml               # TypeScript linting, tests
│
├── api/                             # FastAPI Backend
│   ├── pyproject.toml
│   ├── Dockerfile
│   ├── .env.example
│   ├── alembic.ini
│   ├── alembic/
│   │   ├── env.py
│   │   └── versions/
│   └── src/
│       ├── __init__.py
│       ├── main.py                  # FastAPI app entry
│       ├── core/
│       │   ├── __init__.py
│       │   ├── config.py            # Settings from env
│       │   ├── config.test.py
│       │   ├── logging.py           # Loguru setup
│       │   └── redis.py             # Redis client
│       ├── api/
│       │   ├── __init__.py
│       │   ├── routes.py            # Router aggregation
│       │   ├── predict_router.py    # /predict endpoint
│       │   ├── predict_router.test.py
│       │   ├── lsoa_router.py       # /lsoa/{code} endpoint
│       │   ├── lsoa_router.test.py
│       │   ├── map_router.py        # /map/tiles endpoint
│       │   ├── map_router.test.py
│       │   ├── health_router.py     # /health endpoint
│       │   └── middleware/
│       │       ├── __init__.py
│       │       ├── rate_limit.py    # IP rate limiting
│       │       └── error_handler.py # Global error handling
│       ├── services/
│       │   ├── __init__.py
│       │   ├── prediction_service.py
│       │   ├── prediction_service.test.py
│       │   ├── lsoa_service.py
│       │   ├── lsoa_service.test.py
│       │   ├── signal_service.py    # Investment signal logic
│       │   ├── signal_service.test.py
│       │   └── cache_service.py     # Redis caching logic
│       ├── ml/
│       │   ├── __init__.py
│       │   ├── model_loader.py      # Load pickle models
│       │   ├── model_loader.test.py
│       │   ├── predictor.py         # RCK + XGBoost inference
│       │   ├── predictor.test.py
│       │   └── confidence.py        # Kriging variance → CI
│       ├── spatial/
│       │   ├── __init__.py
│       │   ├── duckdb_client.py     # DuckDB connection
│       │   ├── duckdb_client.test.py
│       │   ├── queries.py           # Spatial SQL queries
│       │   └── boundaries.py        # London bounds validation
│       ├── models/
│       │   ├── __init__.py
│       │   └── schemas.py           # Pydantic models
│       └── data/
│           ├── predictions/         # GeoParquet files
│           │   └── .gitkeep
│           └── models/              # Pickle model files
│               └── .gitkeep
│
├── web/                             # React Frontend
│   ├── package.json
│   ├── tsconfig.json
│   ├── vite.config.ts
│   ├── Dockerfile
│   ├── .env.example
│   ├── index.html
│   └── src/
│       ├── main.tsx                 # React entry
│       ├── App.tsx                  # Root component
│       ├── index.css                # Tailwind imports
│       ├── vite-env.d.ts
│       ├── features/
│       │   ├── map/
│       │   │   ├── MapContainer.tsx
│       │   │   ├── MapContainer.test.tsx
│       │   │   ├── LsoaLayer.tsx
│       │   │   ├── LsoaLayer.test.tsx
│       │   │   ├── MapControls.tsx
│       │   │   ├── hooks/
│       │   │   │   ├── useMapState.ts
│       │   │   │   └── useMapClick.ts
│       │   │   └── types.ts
│       │   ├── prediction/
│       │   │   ├── PredictionPanel.tsx
│       │   │   ├── PredictionPanel.test.tsx
│       │   │   ├── SignalBadge.tsx
│       │   │   ├── ConfidenceBar.tsx
│       │   │   ├── hooks/
│       │   │   │   └── usePrediction.ts
│       │   │   └── types.ts
│       │   └── lsoa/
│       │       ├── LsoaDetail.tsx
│       │       ├── LsoaDetail.test.tsx
│       │       ├── LsoaMetrics.tsx
│       │       ├── CompartmentIndicator.tsx
│       │       ├── hooks/
│       │       │   └── useLsoaData.ts
│       │       └── types.ts
│       ├── components/
│       │   ├── Button.tsx
│       │   ├── Spinner.tsx
│       │   ├── ErrorFallback.tsx
│       │   ├── Disclaimer.tsx       # Footer disclaimer
│       │   └── Layout.tsx
│       ├── hooks/
│       │   └── useApi.ts
│       ├── services/
│       │   └── api.ts               # API client (fetch wrapper)
│       └── types/
│           ├── api.ts               # API response types
│           └── geo.ts               # LngLat, BBox types
│
├── ml/                              # ML Training Pipeline
│   ├── pyproject.toml
│   ├── Dockerfile
│   ├── .env.example
│   ├── notebooks/
│   │   ├── 01_data_exploration.ipynb
│   │   ├── 02_feature_engineering.ipynb
│   │   ├── 03_model_training.ipynb
│   │   ├── 04_validation.ipynb
│   │   └── 05_export.ipynb
│   └── src/
│       ├── __init__.py
│       ├── data/
│       │   ├── __init__.py
│       │   ├── land_registry.py     # Land Registry ingestion
│       │   ├── scansan.py           # ScanSan API client
│       │   ├── boe.py               # Bank of England API
│       │   └── osm.py               # OpenStreetMap amenities
│       ├── features/
│       │   ├── __init__.py
│       │   ├── hedonic.py           # Hedonic features
│       │   ├── spatial.py           # Spatial features
│       │   └── temporal.py          # Temporal features
│       ├── models/
│       │   ├── __init__.py
│       │   ├── rck.py               # Regression-Cokriging
│       │   ├── xgboost_wrapper.py   # XGBoost training
│       │   ├── ensemble.py          # RCK + XGBoost fusion
│       │   └── sir.py               # SIR compartment model
│       ├── validation/
│       │   ├── __init__.py
│       │   ├── spatial_cv.py        # Spatial cross-validation
│       │   ├── temporal_cv.py       # Temporal cross-validation
│       │   └── metrics.py           # MAE, coverage, etc.
│       └── export/
│           ├── __init__.py
│           ├── to_parquet.py        # Export to GeoParquet
│           └── to_pickle.py         # Export models
│
└── data/                            # Shared data (gitignored)
    ├── raw/
    │   ├── land_registry/
    │   └── lsoa_boundaries/
    ├── processed/
    │   └── features/
    └── .gitkeep
```

### Architectural Boundaries

**API Boundaries:**

| Boundary | Entry Point | Responsibility |
|----------|-------------|----------------|
| `/predict` | `api/predict_router.py` | On-demand predictions for arbitrary lat/lng |
| `/lsoa/{code}` | `api/lsoa_router.py` | Pre-computed LSOA summaries |
| `/map/tiles` | `api/map_router.py` | GeoJSON for map rendering |
| `/health` | `api/health_router.py` | Liveness/readiness checks |

**Service Boundaries:**

| Service | Location | Dependencies |
|---------|----------|--------------|
| PredictionService | `services/prediction_service.py` | ModelLoader, DuckDBClient, CacheService |
| LsoaService | `services/lsoa_service.py` | DuckDBClient, CacheService |
| SignalService | `services/signal_service.py` | None (pure logic) |
| CacheService | `services/cache_service.py` | Redis |

**Data Boundaries:**

| Data Type | Storage | Access Pattern |
|-----------|---------|----------------|
| LSOA predictions | `api/data/predictions/*.parquet` | DuckDB query |
| ML models | `api/data/models/*.pkl` | Pickle load at startup |
| Cache | Redis | Key-value with TTL |
| Raw training data | `data/raw/` (gitignored) | ML pipeline only |

### Requirements to Structure Mapping

**FR1-5 (Property Valuation):**
- `api/src/api/predict_router.py` - Endpoint
- `api/src/services/prediction_service.py` - Orchestration
- `api/src/ml/predictor.py` - Model inference
- `api/src/ml/confidence.py` - Confidence intervals

**FR6-11 (Market Analysis):**
- `api/src/services/signal_service.py` - Investment signals
- `api/src/services/lsoa_service.py` - Compartment data
- `ml/src/models/sir.py` - SIR model training

**FR12-16 (Map Visualization):**
- `web/src/features/map/` - All map components
- `api/src/api/map_router.py` - Tile data endpoint
- Mapbox Studio - Vector tileset (external)

**FR17-22 (API Access):**
- `api/src/api/` - All router files
- `api/src/api/middleware/rate_limit.py` - Rate limiting
- `api/src/api/middleware/error_handler.py` - Error responses

**FR23-26 (Data Management):**
- `ml/src/data/` - Data ingestion
- `ml/src/export/` - Export to production formats
- `ml/notebooks/` - Training workflow

**FR27-30 (Transparency):**
- `web/src/features/prediction/ConfidenceBar.tsx` - Confidence display
- `web/src/components/Disclaimer.tsx` - Footer disclaimer

### Integration Points

**API ↔ Frontend:**
```
React Query → fetch() → FastAPI → JSON response
                           ↓
                    Pydantic validation
```

**API ↔ DuckDB:**
```
FastAPI request → DuckDBClient → SQL on GeoParquet → DataFrame → Response
```

**API ↔ Redis:**
```
Request → CacheService.get() → cache hit? → return cached
                                    ↓ miss
                            compute → CacheService.set() → return
```

**ML Pipeline → API:**
```
Training complete → export to_parquet() → api/data/predictions/
                  → export to_pickle() → api/data/models/
                  → restart API → ModelLoader picks up new files
```

### Development Workflow

**Local Development:**
```bash
# Start all services
docker compose up

# API at http://localhost:8000
# Web at http://localhost:5173
# Swagger at http://localhost:8000/docs
```

**Running Tests:**
```bash
# API tests
cd api && pytest src/ -v

# Web tests
cd web && npm test

# ML tests (if any)
cd ml && pytest src/ -v
```

**Adding a New Feature:**
1. Create feature directory in `web/src/features/{name}/`
2. Add router in `api/src/api/{name}_router.py`
3. Add service in `api/src/services/{name}_service.py`
4. Register router in `api/src/api/routes.py`

## Architecture Validation Results

### Coherence Validation ✅

**Decision Compatibility:** All technology choices validated as compatible:
- FastAPI + DuckDB: In-process Python integration
- GeoParquet + DuckDB: Native spatial extension support
- React + react-map-gl + Mapbox: Recommended stack
- Redis: Standard FastAPI caching pattern
- TailwindCSS + Vite: Native plugin support

**Pattern Consistency:** All patterns align with technology choices:
- Python follows PEP 8, TypeScript follows React conventions
- API JSON uses snake_case (Python-native)
- Both stacks support co-located testing
- Feature-based frontend matches component boundaries

**Structure Alignment:** Project structure supports all decisions:
- Monorepo with clear api/web/ml separation
- Service layer boundaries respect single responsibility
- Data boundaries (GeoParquet, Redis, Pickle) clearly defined

### Requirements Coverage Validation ✅

**Functional Requirements Coverage:**

| Category | FRs | Status | Primary Location |
|----------|-----|--------|------------------|
| Property Valuation | FR1-5 | ✅ Covered | `api/src/ml/`, `api/src/services/prediction_service.py` |
| Market Analysis | FR6-11 | ✅ Covered | `api/src/services/signal_service.py`, `ml/src/models/sir.py` |
| Map Visualization | FR12-16 | ✅ Covered | `web/src/features/map/`, Mapbox Studio |
| API Access | FR17-22 | ✅ Covered | `api/src/api/`, middleware |
| Data Management | FR23-26 | ✅ Covered | `ml/src/data/`, `ml/src/export/` |
| Transparency | FR27-30 | ✅ Covered | `web/src/features/prediction/`, `web/src/components/Disclaimer.tsx` |

**Non-Functional Requirements Coverage:**

| Requirement | Target | Architectural Support |
|-------------|--------|----------------------|
| NFR1: /predict latency | < 2s | Model pre-loaded at startup, Redis caching |
| NFR2: /lsoa latency | < 500ms | Pre-computed GeoParquet, Redis pre-warm |
| NFR6: MAE accuracy | < £50k | Validation pipeline in `ml/src/validation/` |
| NFR15: Rate limiting | 100/min/IP | Redis counter in middleware |
| NFR16: No PII | ✅ | No authentication, no user storage |

### Implementation Readiness Validation ✅

**Decision Completeness:**
- ✅ All critical decisions documented with specific versions
- ✅ Starter template commands ready to execute
- ✅ Implementation patterns cover all conflict points
- ✅ Anti-patterns documented with corrections

**Structure Completeness:**
- ✅ Complete file tree with ~80 files specified
- ✅ Every FR mapped to specific file locations
- ✅ Integration points clearly documented
- ✅ Development workflow defined

**Pattern Completeness:**
- ✅ Naming conventions for Python, TypeScript, and API
- ✅ Coordinate standard (GeoJSON [lng, lat]) specified
- ✅ Error handling pattern with Suspense + ErrorBoundary
- ✅ Logging pattern with structured context

### Gap Analysis Results

**No Critical Gaps Found**

**Medium Priority Gaps (address during implementation):**
1. Mapbox tileset upload process - document in Epic 1 story
2. Complete `.env.example` files - create during project scaffolding
3. Docker Compose health checks - add when services are running

**Low Priority Gaps (optional enhancements):**
1. Model file naming convention - suggest `ensemble_v{N}_{YYYYMMDD}.pkl`
2. GeoParquet partitioning strategy - evaluate if performance requires it
3. API client generation - could use openapi-typescript-codegen

### Architecture Completeness Checklist

**✅ Requirements Analysis**
- [x] Project context thoroughly analyzed
- [x] Scale and complexity assessed (High complexity, full-stack)
- [x] Technical constraints identified (solo dev, quarterly refresh, Python ML)
- [x] Cross-cutting concerns mapped (model lifecycle, spatial consistency, observability)

**✅ Architectural Decisions**
- [x] Critical decisions documented with versions
- [x] Technology stack fully specified (FastAPI, React, DuckDB, GeoParquet, Redis)
- [x] Integration patterns defined (API ↔ DuckDB, API ↔ Redis, ML ↔ API)
- [x] Performance considerations addressed (caching, pre-computation, lazy loading)

**✅ Implementation Patterns**
- [x] Naming conventions established (PEP 8, React Standard, snake_case API)
- [x] Structure patterns defined (co-located tests, feature-based frontend)
- [x] Communication patterns specified (React Query, Suspense, ErrorBoundary)
- [x] Process patterns documented (logging, error handling)

**✅ Project Structure**
- [x] Complete directory structure defined (~80 files)
- [x] Component boundaries established (api/web/ml separation)
- [x] Integration points mapped (4 data flow diagrams)
- [x] Requirements to structure mapping complete (all 30 FRs mapped)

### Architecture Readiness Assessment

**Overall Status:** ✅ READY FOR IMPLEMENTATION

**Confidence Level:** HIGH

**Key Strengths:**
1. Clear separation of concerns (API, Web, ML pipeline)
2. Modern, lightweight stack (DuckDB + GeoParquet vs heavy PostGIS)
3. Comprehensive implementation patterns prevent agent conflicts
4. All requirements explicitly mapped to file locations
5. Localhost-first approach enables rapid iteration

**Areas for Future Enhancement (Post-MVP):**
1. Cloud deployment architecture (when ready to go live)
2. API versioning strategy (when breaking changes needed)
3. Horizontal scaling approach (if traffic requires)
4. Model A/B testing infrastructure (for model improvements)

### Implementation Handoff

**AI Agent Guidelines:**
1. Follow all architectural decisions exactly as documented
2. Use implementation patterns consistently across all components
3. Respect project structure and boundaries
4. Refer to this document for all architectural questions
5. When in doubt, check the "Anti-Patterns to Avoid" section

**First Implementation Priority:**
```bash
# 1. Initialize backend
pip install fastapi_template
python3 -m fastapi_template --name realtech2-api --db postgresql --orm sqlalchemy --migrations --redis --routers --ci github --prometheus --loguru

# 2. Initialize frontend
npm create vite@latest web -- --template react-ts
cd web && npm install tailwindcss @tailwindcss/vite react-map-gl mapbox-gl @tanstack/react-query

# 3. Create docker-compose.yml for local development

# 4. Upload LSOA boundaries to Mapbox Studio as vector tileset
```


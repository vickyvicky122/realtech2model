---
stepsCompleted: ['step-01-validate-prerequisites', 'step-02-design-epics', 'step-03-create-stories', 'step-04-final-validation']
status: complete
completedAt: '2026-02-01'
inputDocuments:
  - docs/planning-artifacts/prd.md
  - docs/planning-artifacts/architecture.md
---

# realtech2 - Epic Breakdown

## Overview

This document provides the complete epic and story breakdown for realtech2, decomposing the requirements from the PRD, UX Design if it exists, and Architecture requirements into implementable stories.

## Requirements Inventory

### Functional Requirements

**Property Valuation (FR1-5):**
- FR1: Users can request a property valuation by providing latitude, longitude, and property features
- FR2: Users can view a predicted price with confidence interval for any queryable location
- FR3: Users can see the prediction confidence score (0-1) for any valuation
- FR4: System can generate predictions using the RCK + XGBoost ensemble model
- FR5: System can calculate kriging variance to produce confidence intervals

**Market Analysis (FR6-11):**
- FR6: Users can view the SIR compartment classification (Susceptible/Infected/Recovered) for any LSOA
- FR7: Users can view the transition probability (S→I) for any LSOA
- FR8: Users can view the current yield estimate for any LSOA
- FR9: Users can view an investment signal (BUY/HOLD/AVOID/SELL/STRONG_BUY) for any LSOA
- FR10: Users can view the anomaly score (actual vs predicted deviation) for any LSOA
- FR11: System can classify LSOAs into SIR compartments based on market dynamics

**Map Visualization (FR12-16):**
- FR12: Users can view an interactive map of London showing all LSOAs
- FR13: Users can see LSOAs color-coded by market heat (price growth rate)
- FR14: Users can click on any LSOA to view detailed predictions and metrics
- FR15: Users can zoom and pan the map to explore different areas
- FR16: Users can see LSOA boundaries clearly delineated on the map

**API Access (FR17-20, FR22):**
- FR17: External consumers can request single property predictions via `/predict` endpoint
- FR18: External consumers can retrieve pre-computed LSOA summaries via `/lsoa/{code}` endpoint
- FR19: External consumers can retrieve map tile data via `/map/tiles` endpoint
- FR20: External consumers can check service availability via `/health` endpoint
- FR22: System returns structured JSON error responses with appropriate HTTP codes

**Data Management (FR23-26):**
- FR23: System can ingest new Land Registry transaction data quarterly
- FR24: System can retrain the prediction model with updated data
- FR25: System can validate new model against baseline metrics before deployment
- FR26: System can store pre-computed predictions for all London LSOAs

**Transparency & Trust (FR27-30):**
- FR27: Users can view a summary of the prediction methodology
- FR28: Users can see confidence intervals displayed with every prediction
- FR29: Users can see a disclaimer stating predictions are for informational purposes only
- FR30: Users can understand why confidence is low when predictions have high uncertainty

### NonFunctional Requirements

**Performance:**
- NFR1: API response time (`/predict`) < 2 seconds
- NFR2: API response time (`/lsoa/{code}`) < 500ms
- NFR3: Map initial load time < 5 seconds
- NFR4: Map interaction latency (pan/zoom) < 100ms
- NFR5: LSOA detail popup load < 1 second

**Data Quality & Accuracy:**
- NFR6: Prediction accuracy (MAE) < £50,000
- NFR7: Prediction interval coverage 80% calibration
- NFR8: Baseline improvement > 10% MAE improvement over best baseline
- NFR9: Spatial generalization - Model performs on held-out regions
- NFR10: Temporal generalization - Model trained on past predicts future
- NFR11: Data freshness - Quarterly updates within 2 weeks of Land Registry release

**Integration:**
- NFR12: Land Registry data ingestion - Automated quarterly pipeline
- NFR13: External API fallback - Graceful degradation if ScanSan unavailable
- NFR14: Data format compliance - Valid GeoJSON for spatial responses

**Security (Minimal):**
- NFR16: No PII storage - Server logs only, no user tracking
- NFR17: HTTPS only - All traffic encrypted in transit

**Accessibility (Best-Effort):**
- NFR18: Keyboard navigation - Map and controls usable without mouse
- NFR19: Color contrast - WCAG AA for text elements
- NFR20: Screen reader basics - Alt text for key elements

### Additional Requirements

**From Architecture - Starter Template (CRITICAL for Epic 1 Story 1):**
- Backend: fastapi_template v6.0.0 with PostgreSQL, SQLAlchemy 2.0, Alembic migrations, Redis, GitHub Actions CI, Prometheus metrics, Loguru logging
- Frontend: Vite + React + TypeScript with TailwindCSS 4.x, react-map-gl v8.0, mapbox-gl v3.18.0
- Structure: Monorepo with api/, web/, ml/ directories

**Infrastructure Requirements:**
- Docker Compose for local development orchestration
- Separate api, web, postgres, redis services
- No reverse proxy needed for MVP (localhost only)

**Data Architecture Requirements:**
- Spatial data format: GeoParquet
- Spatial query engine: DuckDB (embedded in API)
- Caching layer: Redis with TTL-based caching
- ML model storage: Pickle/Joblib with version-tagged filenames

**Integration Requirements:**
- Land Registry Price Paid Data (primary data source, quarterly)
- ScanSan API (amenities, market data, growth metrics)
- Bank of England API (base rates, macro indicators)
- OpenStreetMap (amenity density calculations)
- Mapbox (vector tile hosting for LSOA boundaries)

**Observability Requirements:**
- Prometheus metrics endpoint
- Loguru structured logging with environment-based format (JSON for prod, human-readable for dev)
- Model accuracy monitoring
- API latency tracking

**Implementation Patterns (from Architecture):**
- Python: PEP 8 naming (snake_case)
- TypeScript: React standard naming (camelCase variables, PascalCase components)
- API JSON: snake_case for all fields
- Coordinates: GeoJSON convention [longitude, latitude] everywhere
- Tests: Co-located with source files
- Frontend: Feature-based organization (features/map/, features/prediction/, features/lsoa/)
- Error handling: React Suspense + ErrorBoundary pattern
- State management: React Query (TanStack Query)

**Cross-Cutting Concerns:**
- Model Lifecycle Management: Training, validation, staging, production promotion
- Spatial Consistency: Coordinate systems, LSOA boundary versions
- Uncertainty Propagation: Kriging variance → confidence intervals → UI display
- Graceful Degradation: Handling low-data regions, API failures, missing features

### FR Coverage Map

| FR | Epic | Description |
|----|------|-------------|
| FR1 | Epic 1 | Property valuation by lat/lon/features |
| FR2 | Epic 1 | Predicted price with confidence interval |
| FR3 | Epic 1 | Confidence score (0-1) |
| FR4 | Epic 1 | RCK + XGBoost ensemble prediction |
| FR5 | Epic 1 | Kriging variance for confidence intervals |
| FR6 | Epic 2 | SIR compartment classification |
| FR7 | Epic 2 | Transition probability (S→I) |
| FR8 | Epic 2 | Yield estimate per LSOA |
| FR9 | Epic 2 | Investment signal generation |
| FR10 | Epic 2 | Anomaly score |
| FR11 | Epic 2 | LSOA compartment classification |
| FR12 | Epic 3 | Interactive London map |
| FR13 | Epic 3 | Market heat color coding |
| FR14 | Epic 3 | Click-to-view LSOA details |
| FR15 | Epic 3 | Zoom/pan map controls |
| FR16 | Epic 3 | LSOA boundary display |
| FR17 | Epic 1 | /predict endpoint |
| FR18 | Epic 2 | /lsoa/{code} endpoint |
| FR19 | Epic 3 | /map/tiles endpoint |
| FR20 | Epic 1 | /health endpoint |
| FR22 | Epic 4 | Structured error responses |
| FR23 | Epic 5 | Land Registry data ingestion |
| FR24 | Epic 5 | Model retraining |
| FR25 | Epic 5 | Model validation before deployment |
| FR26 | Epic 5 | Pre-computed LSOA predictions storage |
| FR27 | Epic 4 | Methodology summary |
| FR28 | Epic 1 | Confidence interval display |
| FR29 | Epic 4 | Disclaimer |
| FR30 | Epic 3 | Low confidence explanation (in LSOA detail panel) |

## Epic List

### Epic 1: Project Foundation & Core Prediction API
**User Outcome:** Users can get property valuations with confidence intervals via API

This epic establishes the foundation AND delivers the core value proposition - the prediction engine. Includes project scaffolding per Architecture spec (fastapi_template + Vite/React), ML model loading, prediction service, and the /predict endpoint.

**FRs covered:** FR1, FR2, FR3, FR4, FR5, FR17, FR20, FR28

---

### Epic 2: Market Intelligence & Investment Signals
**User Outcome:** Users can understand market dynamics and receive actionable investment signals for any LSOA

Builds on Epic 1's prediction engine to add the SIR epidemiological layer - the product's key differentiator. Includes compartment classification, investment signal generation, anomaly scoring, and the /lsoa endpoint.

**FRs covered:** FR6, FR7, FR8, FR9, FR10, FR11, FR18

---

### Epic 3: Interactive Map Visualization
**User Outcome:** Users can visually explore London's property market through an interactive map dashboard

The frontend experience - Sarah's primary interface for discovery. Includes React frontend with Mapbox integration, LSOA layer with market heat coloring, detail panel, and zoom/pan controls.

**FRs covered:** FR12, FR13, FR14, FR15, FR16, FR19

---

### Epic 4: Platform Trust & Transparency
**User Outcome:** Users can trust the platform through transparency and understand the methodology behind predictions

Polish for production-readiness. Includes structured error responses, methodology page, and disclaimer component.

**FRs covered:** FR22, FR27, FR29

---

### Epic 5: Data Pipeline & Model Lifecycle
**User Outcome:** Admins can refresh data quarterly and validate model accuracy before deployment

Operational capability for long-term sustainability. Includes Land Registry data ingestion, model retraining scripts, validation pipeline, and pre-computed prediction export.

**FRs covered:** FR23, FR24, FR25, FR26

---

## Epic 1: Project Foundation & Core Prediction API

**Goal:** Establish the development environment and deliver the core prediction capability so users can get property valuations with confidence intervals via API.

### Story 1.1: Project Scaffolding & Development Environment

**As a** developer,
**I want** the project scaffolded with FastAPI backend, React frontend, and Docker Compose orchestration,
**So that** I have a working development environment to build features on.

**Acceptance Criteria:**

**Given** a fresh clone of the repository
**When** I run `docker compose up`
**Then** the API server starts on port 8000
**And** the web dev server starts on port 5173
**And** PostgreSQL and Redis services are running

**Given** the API is running
**When** I navigate to http://localhost:8000/docs
**Then** I see the FastAPI Swagger UI

**Given** the web server is running
**When** I navigate to http://localhost:5173
**Then** I see the React app placeholder

**Technical Notes:**
- Use fastapi_template with flags from Architecture doc
- Use Vite + React + TypeScript as specified
- Structure: api/, web/, ml/ directories
- Include .env.example files

---

### Story 1.2: Spatial Data Layer with DuckDB

**As a** developer,
**I want** a DuckDB client that can query GeoParquet files and validate London coordinates,
**So that** the prediction service can access spatial data efficiently.

**Acceptance Criteria:**

**Given** GeoParquet files exist in `api/data/predictions/`
**When** I call the DuckDB client with a spatial query
**Then** it returns data as a pandas DataFrame

**Given** coordinates within London bounds (roughly -0.51 to 0.33 lng, 51.28 to 51.69 lat)
**When** I call `validate_london_bounds(lng, lat)`
**Then** it returns True

**Given** coordinates outside London bounds
**When** I call `validate_london_bounds(lng, lat)`
**Then** it returns False

**Given** the API starts
**When** the DuckDB client initializes
**Then** it loads the spatial extension and connects to GeoParquet files

**Technical Notes:**
- Implement in `api/src/spatial/duckdb_client.py`
- Use [lng, lat] coordinate order per Architecture
- Include `api/src/spatial/boundaries.py` for London validation

---

### Story 1.3: ML Model Loading & Prediction Service

**As a** developer,
**I want** a model loader that loads pickle files and a prediction service that generates valuations with confidence intervals,
**So that** the API can serve property predictions.

**Acceptance Criteria:**

**Given** a versioned model file exists at `api/data/models/ensemble_v1_*.pkl`
**When** the API starts
**Then** the model loader loads the latest model version into memory

**Given** a loaded model and valid input features (lat, lng, property features)
**When** I call `predictor.predict(lat, lng, features)`
**Then** it returns a prediction with `predicted_price`, `confidence_interval` (tuple), and `confidence` score

**Given** the prediction service
**When** calculating confidence intervals
**Then** it uses kriging variance to produce calibrated intervals (targeting 80% coverage)

**Given** no model file exists
**When** the API starts
**Then** it logs an error and the /predict endpoint returns 503 Service Unavailable

**Technical Notes:**
- Implement in `api/src/ml/model_loader.py` and `api/src/ml/predictor.py`
- Confidence calculation in `api/src/ml/confidence.py`
- Model files are Pickle/Joblib format

---

### Story 1.4: Health Check Endpoint

**As an** API consumer,
**I want** a /health endpoint that reports service status,
**So that** I can monitor if the API is operational.

**Acceptance Criteria:**

**Given** the API is running and model is loaded
**When** I GET `/health`
**Then** I receive HTTP 200 with `{"status": "healthy", "model_loaded": true}`

**Given** the API is running but model failed to load
**When** I GET `/health`
**Then** I receive HTTP 200 with `{"status": "degraded", "model_loaded": false}`

**Given** the API is running
**When** I GET `/health`
**Then** response time is < 100ms

**Technical Notes:**
- Implement in `api/src/api/health_router.py`
- Covers FR20

---

### Story 1.5: Predict Endpoint

**As an** API consumer,
**I want** a /predict endpoint that accepts coordinates and features and returns a property valuation,
**So that** I can get predictions for any London location.

**Acceptance Criteria:**

**Given** valid coordinates and property features
**When** I POST to `/predict` with `{"lng": -0.1276, "lat": 51.5074, "features": {...}}`
**Then** I receive HTTP 200 with:
```json
{
  "predicted_price": 450000,
  "confidence_interval": [405000, 495000],
  "confidence": 0.82,
  "lsoa_code": "E01000001"
}
```

**Given** coordinates outside London bounds
**When** I POST to `/predict`
**Then** I receive HTTP 400 with `{"error": "Coordinates outside London", "code": "INVALID_COORDINATES"}`

**Given** missing required fields
**When** I POST to `/predict`
**Then** I receive HTTP 422 with validation error details

**Given** a valid prediction request
**When** the prediction is served
**Then** response time is < 2 seconds (NFR1)

**Given** any /predict response
**When** confidence interval is returned
**Then** it always includes both lower and upper bounds (FR28)

**Technical Notes:**
- Implement in `api/src/api/predict_router.py`
- Use Pydantic models in `api/src/models/schemas.py`
- Covers FR1, FR2, FR3, FR4, FR5, FR17, FR28

## Epic 2: Market Intelligence & Investment Signals

**Goal:** Add SIR epidemiological analysis and investment signal generation so users can understand market dynamics and receive actionable signals for any LSOA.

### Story 2.1: SIR Compartment Classification Service

**As a** developer,
**I want** a service that classifies LSOAs into SIR compartments and calculates transition probabilities,
**So that** the platform can identify where areas are in the gentrification cycle.

**Acceptance Criteria:**

**Given** an LSOA code
**When** I call `get_compartment(lsoa_code)`
**Then** it returns one of: `"S"` (Susceptible), `"I"` (Infected), `"R"` (Recovered)

**Given** an LSOA in the Susceptible compartment
**When** I call `get_transition_probability(lsoa_code)`
**Then** it returns the S→I probability as a float between 0 and 1

**Given** an LSOA in the Infected or Recovered compartment
**When** I call `get_transition_probability(lsoa_code)`
**Then** it returns 0.0 (already transitioned)

**Given** compartment data is pre-computed in GeoParquet
**When** the service queries for compartment
**Then** response time is < 100ms

**Technical Notes:**
- Implement in `api/src/services/compartment_service.py`
- Compartments pre-computed by ML pipeline, stored in GeoParquet
- Covers FR6, FR7, FR11

---

### Story 2.2: Market Metrics Service

**As a** developer,
**I want** a service that calculates yield estimates and anomaly scores for LSOAs,
**So that** users can assess investment potential quantitatively.

**Acceptance Criteria:**

**Given** an LSOA code
**When** I call `get_yield(lsoa_code)`
**Then** it returns the estimated rental yield as a percentage (e.g., 5.8)

**Given** an LSOA code
**When** I call `get_anomaly_score(lsoa_code)`
**Then** it returns the deviation between actual and predicted prices as a percentage (negative = undervalued)

**Given** an LSOA with anomaly_score < -10%
**When** the score is displayed
**Then** it indicates the area is potentially undervalued

**Given** metrics data is pre-computed in GeoParquet
**When** the service queries for metrics
**Then** response time is < 100ms

**Technical Notes:**
- Implement in `api/src/services/metrics_service.py`
- Covers FR8, FR10

---

### Story 2.3: Investment Signal Service

**As a** developer,
**I want** a service that generates investment signals based on compartments, yield, and anomaly scores,
**So that** users receive clear, actionable recommendations.

**Acceptance Criteria:**

**Given** an LSOA with: compartment=S, transition_prob>0.3, yield>5%, anomaly<-10%
**When** I call `get_signal(lsoa_code)`
**Then** it returns `"STRONG_BUY"` with reason explaining the signal

**Given** an LSOA with: compartment=S, moderate metrics
**When** I call `get_signal(lsoa_code)`
**Then** it returns `"BUY"` with reason

**Given** an LSOA with: compartment=I (mid-cycle)
**When** I call `get_signal(lsoa_code)`
**Then** it returns `"HOLD"` with reason

**Given** an LSOA with: compartment=R (peaked)
**When** I call `get_signal(lsoa_code)`
**Then** it returns `"AVOID"` or `"SELL"` with reason

**Given** an LSOA with confidence < 0.5
**When** I call `get_signal(lsoa_code)`
**Then** it returns `"FILTERED"` with reason "Low prediction confidence"

**Given** any signal response
**When** signal is returned
**Then** it includes `signal` (enum) and `signal_reason` (string)

**Technical Notes:**
- Implement in `api/src/services/signal_service.py`
- Pure business logic, no database access (uses other services)
- Covers FR9

---

### Story 2.4: LSOA Summary Endpoint

**As an** API consumer,
**I want** a /lsoa/{code} endpoint that returns all metrics for an LSOA,
**So that** I can get comprehensive market intelligence in one call.

**Acceptance Criteria:**

**Given** a valid LSOA code
**When** I GET `/lsoa/E01000001`
**Then** I receive HTTP 200 with:
```json
{
  "lsoa_code": "E01000001",
  "predicted_price": 450000,
  "confidence_interval": [405000, 495000],
  "confidence": 0.82,
  "compartment": "S",
  "transition_prob": 0.35,
  "yield_pct": 5.8,
  "anomaly_score": -12.3,
  "signal": "STRONG_BUY",
  "signal_reason": "Undervalued by 12%, Susceptible with 35% transition probability"
}
```

**Given** an invalid LSOA code
**When** I GET `/lsoa/INVALID`
**Then** I receive HTTP 404 with `{"error": "LSOA not found", "code": "LSOA_NOT_FOUND"}`

**Given** a valid LSOA request
**When** the response is served
**Then** response time is < 500ms (NFR2)

**Technical Notes:**
- Implement in `api/src/api/lsoa_router.py`
- Aggregates data from compartment, metrics, and signal services
- Covers FR18

## Epic 3: Interactive Map Visualization

**Goal:** Build the interactive map dashboard so users can visually explore London's property market, see market heat, and click LSOAs for detailed information.

### Story 3.1: Map Container & Mapbox Integration

**As a** user,
**I want** an interactive map of London that I can pan and zoom,
**So that** I can explore different areas of the city.

**Acceptance Criteria:**

**Given** I navigate to the application
**When** the page loads
**Then** I see an interactive map centered on London (approximately -0.1276, 51.5074)

**Given** the map is displayed
**When** I use scroll wheel or pinch gesture
**Then** the map zooms in/out smoothly

**Given** the map is displayed
**When** I click and drag
**Then** the map pans to follow my movement

**Given** the map is loading
**When** initial render occurs
**Then** map loads within 5 seconds (NFR3)

**Given** I interact with the map
**When** I pan or zoom
**Then** response latency is < 100ms (NFR4)

**Technical Notes:**
- Implement in `web/src/features/map/MapContainer.tsx`
- Use react-map-gl v8.0 + mapbox-gl v3.18.0 per Architecture
- Set up React Query provider in App.tsx
- Covers FR12, FR15

---

### Story 3.2: LSOA Boundary Layer

**As a** user,
**I want** to see LSOA boundaries clearly delineated on the map,
**So that** I can identify distinct areas of London.

**Acceptance Criteria:**

**Given** the map is loaded
**When** I view the map at appropriate zoom level
**Then** I see ~5,000 LSOA polygon boundaries covering London

**Given** LSOA boundaries are displayed
**When** I look at any area
**Then** boundaries are clearly visible with distinct outlines

**Given** the map with boundaries
**When** I zoom out to see all of London
**Then** performance remains smooth (no lag)

**Given** the map
**When** LSOA layer loads
**Then** it uses Mapbox vector tiles (not client-side GeoJSON) for performance

**Technical Notes:**
- Implement in `web/src/features/map/LsoaLayer.tsx`
- Vector tileset uploaded to Mapbox Studio (pre-requisite)
- Covers FR16

---

### Story 3.3: Market Heat Coloring

**As a** user,
**I want** to see LSOAs color-coded by market heat (price growth rate),
**So that** I can quickly identify hot vs cool areas.

**Acceptance Criteria:**

**Given** the map with LSOA boundaries
**When** market heat data is loaded
**Then** each LSOA is filled with a color representing its heat level

**Given** market heat coloring
**When** I view the legend
**Then** I understand: Red = hot (high growth), Green = opportunity (low/negative growth)

**Given** an LSOA with high price growth (>10% annually)
**When** displayed on map
**Then** it appears in red/orange spectrum

**Given** an LSOA with low/negative growth
**When** displayed on map
**Then** it appears in green/blue spectrum

**Given** heat data updates
**When** new data is fetched from API
**Then** colors update dynamically without full page reload

**Technical Notes:**
- Extend `web/src/features/map/LsoaLayer.tsx`
- Fetch prediction data via React Query, join client-side by LSOA code
- Use data-driven styling in Mapbox
- Covers FR13

---

### Story 3.4: LSOA Detail Panel

**As a** user,
**I want** to click on any LSOA and see detailed predictions and metrics,
**So that** I can evaluate specific areas for investment.

**Acceptance Criteria:**

**Given** the map is displayed
**When** I click on an LSOA polygon
**Then** a detail panel appears showing that LSOA's information

**Given** I click on an LSOA
**When** the detail panel loads
**Then** it displays:
- LSOA code
- Predicted price with confidence interval
- Confidence score
- SIR compartment (S/I/R)
- Transition probability
- Yield percentage
- Anomaly score
- Investment signal with reason

**Given** I click on an LSOA
**When** detail panel loads
**Then** it loads within 1 second (NFR5)

**Given** the detail panel is open
**When** I click elsewhere on the map
**Then** the panel closes or updates to new LSOA

**Given** the detail panel
**When** confidence is below 0.5
**Then** a warning is displayed explaining low confidence

**Technical Notes:**
- Implement click handler in `web/src/features/map/hooks/useMapClick.ts`
- Implement panel in `web/src/features/lsoa/LsoaDetail.tsx`
- Fetch data from /lsoa/{code} endpoint via React Query
- Use Suspense for loading state per Architecture
- Covers FR14

---

### Story 3.5: Map Tiles Endpoint

**As a** frontend developer,
**I want** a /map/tiles endpoint that serves LSOA prediction data as GeoJSON,
**So that** the map can color LSOAs by market heat.

**Acceptance Criteria:**

**Given** the API is running
**When** I GET `/map/tiles`
**Then** I receive GeoJSON FeatureCollection with all LSOA summaries

**Given** the GeoJSON response
**When** parsed by the frontend
**Then** each feature has properties: `lsoa_code`, `market_heat`, `predicted_price`, `signal`

**Given** the endpoint
**When** data is requested
**Then** response is valid GeoJSON per NFR14

**Given** the endpoint
**When** caching is configured
**Then** response is cached in Redis with quarterly TTL

**Technical Notes:**
- Implement in `api/src/api/map_router.py`
- Return lightweight summary data (not full LSOA details)
- Consider pagination or bbox filtering for performance if needed
- Covers FR19

## Epic 4: Platform Trust & Transparency

**Goal:** Add transparency features and consistent error handling so users can trust the platform.


### Story 4.1: Structured Error Responses

**As an** API consumer,
**I want** consistent, structured error responses from all endpoints,
**So that** I can handle errors programmatically.

**Acceptance Criteria:**

**Given** any API error occurs
**When** error response is returned
**Then** it follows the format:
```json
{
  "error": "Human-readable message",
  "code": "MACHINE_READABLE_CODE",
  "details": {}
}
```

**Given** a validation error (missing/invalid fields)
**When** HTTP 422 is returned
**Then** `details` contains field-specific error information

**Given** a not found error
**When** HTTP 404 is returned
**Then** `code` is `"LSOA_NOT_FOUND"` or `"RESOURCE_NOT_FOUND"`

**Given** a server error
**When** HTTP 500 is returned
**Then** `code` is `"INTERNAL_ERROR"` and no sensitive details are exposed

**Given** coordinates outside London
**When** validation fails
**Then** `code` is `"INVALID_COORDINATES"`

**Technical Notes:**
- Implement in `api/src/api/middleware/error_handler.py`
- Use FastAPI exception handlers
- Log errors with context via Loguru
- Covers FR22

---

### Story 4.2: Methodology Summary Component

**As a** user,
**I want** to understand how predictions are generated,
**So that** I can trust the platform's outputs.

**Acceptance Criteria:**

**Given** I'm on the application
**When** I click "How it works" or similar link
**Then** I see a methodology summary explaining the prediction approach

**Given** the methodology page/modal
**When** I read it
**Then** it explains (in plain language):
- RCK + XGBoost ensemble approach
- What confidence scores mean
- What SIR compartments represent
- Data sources used (Land Registry, etc.)

**Given** the methodology content
**When** displayed
**Then** it does NOT reveal exact feature weights or proprietary algorithms

**Given** the methodology page
**When** I'm done reading
**Then** I can easily return to the map

**Technical Notes:**
- Implement in `web/src/components/Methodology.tsx` or modal
- Keep content concise (1-2 screens max)
- Covers FR27

---

### Story 4.3: Disclaimer Footer

**As a** user,
**I want** to see a disclaimer stating predictions are for informational purposes,
**So that** I understand this is not financial advice.

**Acceptance Criteria:**

**Given** any page in the application
**When** I view the page
**Then** a footer disclaimer is visible

**Given** the disclaimer
**When** I read it
**Then** it states: "For informational purposes only. Not financial advice. Model predictions involve uncertainty."

**Given** the disclaimer
**When** displayed
**Then** it is non-intrusive (footer, not modal/popup)

**Given** the disclaimer
**When** styled
**Then** it meets WCAG AA contrast requirements (NFR19)

**Technical Notes:**
- Implement in `web/src/components/Disclaimer.tsx`
- Include in `web/src/components/Layout.tsx` as persistent footer
- Covers FR29

## Epic 5: Data Pipeline & Model Lifecycle

**Goal:** Build the data refresh and model retraining pipeline so admins can keep predictions current with quarterly Land Registry updates.

### Story 5.1: Land Registry Data Ingestion

**As an** admin,
**I want** to ingest new Land Registry transaction data,
**So that** the model can be retrained with current market information.

**Acceptance Criteria:**

**Given** new Land Registry Price Paid data is available (quarterly CSV)
**When** I run the ingestion script
**Then** new transactions are parsed and stored in the data pipeline

**Given** Land Registry data
**When** ingested
**Then** it extracts: price, date, postcode, property type, new/old, duration (freehold/leasehold)

**Given** ingested data
**When** validated
**Then** records with missing critical fields are logged and excluded

**Given** the ingestion process
**When** complete
**Then** it reports: total records processed, records accepted, records rejected

**Given** the raw data
**When** stored
**Then** it's saved to `data/raw/land_registry/` with date-stamped filename

**Technical Notes:**
- Implement in `ml/src/data/land_registry.py`
- Source: https://www.gov.uk/government/statistical-data-sets/price-paid-data-downloads
- Covers FR23

---

### Story 5.2: Feature Engineering Pipeline

**As a** data scientist,
**I want** to transform raw transaction data into model features,
**So that** the model can learn from structured inputs.

**Acceptance Criteria:**

**Given** raw Land Registry data
**When** feature engineering runs
**Then** it produces hedonic features: property type encoding, age, size proxies

**Given** raw data with postcodes
**When** feature engineering runs
**Then** it geocodes to lat/lng and assigns LSOA codes

**Given** location data
**When** spatial features are computed
**Then** it calculates: distance to tube, amenity density, neighboring LSOA characteristics

**Given** temporal data
**When** features are computed
**Then** it calculates: price trends, seasonality indicators, time since last sale

**Given** all features
**When** pipeline completes
**Then** output is saved to `data/processed/features/` as Parquet

**Technical Notes:**
- Implement in `ml/src/features/` (hedonic.py, spatial.py, temporal.py)
- May call ScanSan API for amenity data (with graceful fallback per NFR13)
- Covers FR23, FR24

---

### Story 5.3: Model Training Pipeline

**As a** data scientist,
**I want** to retrain the RCK + XGBoost ensemble model,
**So that** predictions reflect current market conditions.

**Acceptance Criteria:**

**Given** processed feature data
**When** training pipeline runs
**Then** it trains the Regression-Cokriging component for spatial correlation

**Given** processed feature data
**When** training pipeline runs
**Then** it trains the XGBoost component for non-linear interactions

**Given** both model components
**When** ensemble is created
**Then** predictions combine RCK and XGBoost outputs

**Given** training process
**When** complete
**Then** model is saved to `ml/outputs/` with version tag (e.g., `ensemble_v2_20260201.pkl`)

**Given** training
**When** SIR compartments are computed
**Then** each LSOA is classified as S, I, or R based on price dynamics

**Technical Notes:**
- Implement in `ml/src/models/` (rck.py, xgboost_wrapper.py, ensemble.py, sir.py)
- Covers FR24

---

### Story 5.4: Model Validation Pipeline

**As a** data scientist,
**I want** to validate the new model against baseline metrics,
**So that** I only deploy models that meet accuracy targets.

**Acceptance Criteria:**

**Given** a trained model
**When** validation runs
**Then** it computes MAE on holdout test set

**Given** validation results
**When** MAE < £50,000
**Then** model passes primary accuracy check (NFR6)

**Given** validation results
**When** comparing to baselines (hedonic-only, XGBoost-only, kNN, RF, repeat-sales)
**Then** new model must beat ALL baselines by >10% MAE (NFR8)

**Given** validation
**When** spatial cross-validation runs
**Then** model generalizes to held-out geographic regions (NFR9)

**Given** validation
**When** temporal cross-validation runs
**Then** model trained on earlier data predicts later periods (NFR10)

**Given** prediction intervals
**When** coverage is calculated
**Then** 80% of actual prices fall within predicted intervals (NFR7)

**Given** validation results
**When** any check fails
**Then** model is NOT promoted and failure reasons are logged

**Technical Notes:**
- Implement in `ml/src/validation/` (spatial_cv.py, temporal_cv.py, metrics.py)
- Covers FR25

---

### Story 5.5: Prediction Export & Deployment

**As an** admin,
**I want** to export validated predictions to production format,
**So that** the API serves updated data.

**Acceptance Criteria:**

**Given** a validated model
**When** export runs
**Then** predictions are generated for all ~5,000 London LSOAs

**Given** LSOA predictions
**When** exported
**Then** output is GeoParquet format with: lsoa_code, predicted_price, confidence_interval, confidence, compartment, transition_prob, yield_pct, anomaly_score, signal

**Given** exported predictions
**When** saved
**Then** file is placed in `api/data/predictions/` with version tag

**Given** validated model file
**When** promoted
**Then** it's copied to `api/data/models/` for API to load

**Given** new data in production locations
**When** API restarts
**Then** it loads the latest model and predictions automatically

**Given** successful deployment
**When** complete
**Then** old model/prediction files are archived (not deleted)

**Technical Notes:**
- Implement in `ml/src/export/` (to_parquet.py, to_pickle.py)
- Covers FR26

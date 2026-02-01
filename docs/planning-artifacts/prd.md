---
stepsCompleted: ['step-01-init', 'step-02-discovery', 'step-03-success', 'step-04-journeys', 'step-05-domain', 'step-06-innovation', 'step-07-project-type', 'step-08-scoping', 'step-09-functional', 'step-10-nonfunctional', 'step-11-polish', 'step-12-complete']
status: complete
completedAt: '2026-01-31'
inputDocuments:
  - docs/brainstorming/brainstorming-session-2026-01-31.md
  - user-provided-project-overview
documentCounts:
  briefs: 0
  research: 0
  brainstorming: 1
  projectDocs: 0
  userProvided: 1
workflowType: 'prd'
classification:
  projectType: 'web_app_api_backend'
  domain: 'fintech_scientific'
  complexity: 'high'
  projectContext: 'greenfield'
---

# Product Requirements Document - realtech2

**Author:** winner
**Date:** 2026-01-31

## Executive Summary

**realtech2** is a spatio-temporal housing market analysis platform for London that combines Regression-Cokriging (geostatistics), XGBoost (machine learning), and a novel epidemiological framework (SIR compartment models) to predict property valuations and identify investment opportunities. The platform provides an interactive map dashboard and public API, targeting retail investors who lack deep real estate expertise but want data-driven insights into which areas are undervalued and likely to appreciate.

**Key Differentiator:** First application of epidemiological dynamics (gentrification R₀, S→I→R compartments) to property markets, providing a "timing edge" beyond traditional valuation models.

**MVP Focus:** Problem-solving MVP to validate model accuracy (MAE <£50k, beat all baselines by 10%+) before prioritizing user growth.

## Success Criteria

### User Success

- **Actionable Clarity**: Investors can identify investment opportunities within 5 minutes of exploring the map or querying a location
- **Confidence to Act**: When overall metrics align (yield >5%, anomaly <-10%, favorable compartment), the signal is clear enough to proceed without needing deep geostatistics knowledge
- **Trust Through Transparency**: Prediction confidence displayed with every valuation; users understand when the model is uncertain
- **"Aha!" Moment**: Seeing a property/area flagged as undervalued before the broader market catches on

### Business Success

| Timeframe | Success Metric |
|-----------|----------------|
| 3 months | Model validated: MAE <£50k, beats all baselines by 10%+, 80% coverage calibration |
| 6 months | MVP live with 10+ beta users providing feedback on usefulness |
| 12 months | Demonstrated prediction accuracy over multiple quarters; community/word-of-mouth growth |

### Technical Success

| Metric | Target |
|--------|--------|
| MAE | < £50,000 on holdout set |
| Prediction interval coverage | 80% calibration |
| API latency (`/predict`) | < 2 seconds |
| Baseline comparison | Outperform ALL: hedonic-only, XGBoost, Random Forest, kNN, repeat-sales index |
| Spatial CV | Model generalizes to held-out regions |
| Temporal CV | Model trained on earlier data predicts later periods accurately |

### Measurable Outcomes

- Beat best baseline by at least 10% on MAE
- 80% of prediction intervals contain actual sale price
- Investment signals (STRONG_BUY) historically correlate with above-market returns in backtesting

## Product Scope

### MVP - Minimum Viable Product

- London coverage at LSOA granularity, quarterly updates
- Core RCK + XGBoost ensemble model
- Interactive map with price surface and market heat visualization
- `/predict` API endpoint with lat/lon/features input
- Investment signal generation (BUY/HOLD/AVOID/SELL)
- Basic confidence intervals on predictions

### Growth Features (Post-MVP)

- SIR compartment overlay and transition probability display
- Anomaly detection highlighting undervalued properties
- Natural language interpretation of market insights
- User accounts, saved searches, alerts
- Historical backtesting dashboard
- Additional data layers (flood risk, air quality, amenity density)

### Vision (Future)

- Expansion beyond London to other UK cities
- Rental yield predictions (calibrated from sales model)
- Portfolio optimization recommendations
- Real-time data feeds and more frequent updates
- Mobile app for on-the-go property scouting

## User Journeys

> **Note:** These journeys explore the full product vision. Some revealed capabilities (batch API, admin dashboard, comparison view, webhooks, billing) are explicitly deferred to post-MVP phases. See "Project Scoping" section for MVP boundaries.

### Journey 1: Sarah the Retail Investor - Discovery to Decision

**Persona**: Sarah, 34, marketing manager with £150k savings. Wants property investment exposure but intimidated by the complexity. Has been burned before by "hot tips" that didn't pan out.

**Opening Scene**:
Sarah opens her laptop on a Sunday evening after reading yet another article about London property prices. She's frustrated—every neighborhood she researches seems either overpriced or sketchy. She doesn't know how to tell if an area is "up and coming" or just cheap for a reason. She finds realtech2 through a Google search for "London property investment analysis."

**Rising Action**:
She lands on the interactive map. Immediately, she sees London color-coded by market heat. She zooms into areas she knows—Hackney looks red (hot), Barking shows green (opportunity). She clicks on an LSOA in Barking and sees:
- Predicted price: £380,000 (±£45,000)
- Current yield: 5.8%
- Signal: **BUY** - "Undervalued by 12%, Susceptible compartment with 35% transition probability"
- Confidence: 78%

She doesn't fully understand "compartment" but the summary is clear: this area is likely to heat up soon, and properties here are currently underpriced relative to fundamentals.

**Climax**:
She compares three LSOAs she's been considering. The dashboard shows one is already "Recovered" (peaked), one is "Infected" (mid-cycle), and Barking is "Susceptible" (early opportunity). For the first time, she feels like she has an edge—information that her estate agent doesn't show her.

**Resolution**:
Sarah bookmarks Barking, sets an alert for new listings in that LSOA, and starts her property search with confidence. She knows *why* she's looking there, not just following a hunch. Three months later, she purchases a flat. The platform's prediction interval included the actual price, and six months later, comparable sales suggest she bought at 8% below market.

**Requirements Revealed**:
- Interactive map with color-coded market heat
- Click-to-view LSOA details (price prediction, yield, signal, confidence)
- Plain-language signal explanations
- Comparison view for multiple areas
- Alert/bookmark functionality
- Prediction interval display

### Journey 2: Sarah's Edge Case - Uncertainty and Recovery

**Opening Scene**:
Sarah queries a property she found on Rightmove. The address is in a transitional area—half gentrified, half industrial. She plugs in the postcode.

**Rising Action**:
The prediction comes back: £425,000 (±£85,000). Confidence: 52%. Signal: **FILTERED** - "Low prediction confidence."

Sarah frowns. What does this mean? She clicks "Why?" and sees: "Limited transaction data in this LSOA (12 sales in past 2 years). High spatial variance due to mixed-use zoning."

**Climax**:
The system suggests: "Consider nearby LSOAs with similar characteristics but higher data density for more reliable estimates." It shows three adjacent areas with 75%+ confidence predictions.

**Resolution**:
Sarah understands this isn't a "no"—it's a "we're not sure, and here's why." She appreciates the honesty and uses the suggested alternatives to triangulate. She decides to wait for more market data before pursuing the original property.

**Requirements Revealed**:
- Confidence explanation ("Why is confidence low?")
- Alternative suggestions when data is sparse
- Transparent uncertainty communication
- Graceful handling of edge cases (don't just say "no data")

### Journey 3: Marcus the Professional Analyst - Deep Dive and API Integration

**Persona**: Marcus, 41, works for a boutique property investment fund. Manages a £20M portfolio. Needs to screen hundreds of opportunities and justify recommendations to partners with data.

**Opening Scene**:
Marcus receives a list of 50 potential acquisitions from his sourcing team. He needs to quickly filter to the top 10 worth deeper due diligence. Manually researching each would take days.

**Rising Action**:
He exports the list as CSV and uses the `/predict` API to batch-score all 50 properties. Within 30 seconds, he has predictions, confidence intervals, anomaly scores, and investment signals for all 50. He filters to anomaly_score < -10% AND confidence > 0.7 AND signal IN ('BUY', 'STRONG_BUY'). Eight properties remain.

**Climax**:
For his partner meeting, he generates a report showing each property's predicted value vs. asking price, the spatial context (neighboring LSOA trends), and historical model accuracy for that region. His partners can see the methodology isn't a black box.

**Resolution**:
The fund acquires three of the eight properties. Marcus integrates the API into their deal-flow pipeline, automatically scoring new opportunities as they come in. He becomes the team's "data edge."

**Requirements Revealed**:
- Batch prediction API endpoint
- CSV export/import
- Filtering and sorting by multiple metrics
- Report generation with methodology transparency
- Historical accuracy statistics by region
- API documentation and developer experience

### Journey 4: Priya the Platform Admin - Model Monitoring and Data Refresh

**Persona**: Priya, 29, data engineer on the realtech2 team. Responsible for keeping the model accurate and the platform running.

**Opening Scene**:
It's the first Monday of Q2. Land Registry released new transaction data for Q1. Priya needs to ingest the data, retrain the model, validate it hasn't degraded, and push updated predictions to production.

**Rising Action**:
She logs into the admin dashboard. The "Data Pipeline" panel shows: "New Land Registry data available: 45,000 transactions." She clicks "Ingest" and monitors the ETL progress.

Once ingested, she triggers model retraining. The system runs spatial CV and temporal CV automatically, comparing new model vs. production model:
- New model MAE: £47,200
- Production model MAE: £49,800
- Improvement: 5.2%

**Climax**:
The validation dashboard shows one concern: "Region E14 (Canary Wharf) shows 18% degradation in prediction accuracy." Priya drills down—a new luxury development skewed the training data. She flags E14 for manual review and excludes the outlier transactions.

**Resolution**:
After adjustments, she promotes the new model to production. The map updates overnight. She sets an alert to monitor E14 accuracy over the next quarter. Users see fresher predictions without knowing the work behind the scenes.

**Requirements Revealed**:
- Admin dashboard with data pipeline visibility
- One-click data ingestion from Land Registry
- Automated model retraining and validation
- Model comparison metrics (MAE, by-region breakdown)
- Anomaly flagging in training data
- Model promotion workflow (staging → production)
- Regional accuracy monitoring and alerts

### Journey 5: Dev the API Consumer - Third-Party Integration

**Persona**: Dev, 36, CTO of a proptech startup that helps landlords manage portfolios. Wants to add valuation estimates to their platform.

**Opening Scene**:
Dev's users keep asking: "What's my property worth now?" His platform tracks rental income but not valuations. He doesn't want to build a valuation model from scratch.

**Rising Action**:
He finds realtech2's API documentation. The `/predict` endpoint is straightforward. He signs up for an API key, tests it in Postman, gets a response in 800ms with predicted_price, confidence_interval, confidence_score, signal, and last_updated fields.

**Climax**:
He integrates it into his landlord dashboard. Now, when a landlord views their property, they see an estimated current value with confidence interval—powered by realtech2 (with attribution). His users love it.

**Resolution**:
Dev's platform differentiates itself with valuation insights. He becomes a paying API customer with 10,000 calls/month. He requests a webhook for model updates so his cached values stay fresh.

**Requirements Revealed**:
- Clean, RESTful API design
- API key authentication
- Clear documentation with examples
- Fast response times (<2s target)
- Webhook notifications for model updates
- Usage tiers and billing
- Attribution/branding guidelines

### Journey Requirements Summary

| Capability | Journeys |
|------------|----------|
| Interactive map with market heat | Sarah (1) |
| LSOA detail view (prediction, yield, signal) | Sarah (1, 2) |
| Plain-language signal explanations | Sarah (1, 2) |
| Comparison view for multiple areas | Sarah (1) |
| Confidence explanation | Sarah (2) |
| Alternative suggestions for low-confidence areas | Sarah (2) |
| Batch prediction API | Marcus (3) |
| Filtering/sorting by metrics | Marcus (3) |
| Report generation | Marcus (3) |
| Historical accuracy by region | Marcus (3) |
| Admin dashboard - data pipeline | Priya (4) |
| Automated model retraining/validation | Priya (4) |
| Model comparison and promotion | Priya (4) |
| Regional accuracy monitoring | Priya (4) |
| REST API with authentication | Dev (5) |
| API documentation | Dev (5), Marcus (3) |
| Webhooks for model updates | Dev (5) |
| Usage tiers and billing | Dev (5) |

## Domain-Specific Requirements

### Regulatory Position

- **Classification**: General information/education tool, not regulated financial advice
- **FCA Status**: No authorization required - positioned as market analysis, not investment recommendations
- **Signal Framing**: Terms like "BUY" and "STRONG_BUY" are analytical signals based on model outputs, not personal recommendations

### Data & Privacy

- **User Data**: No user accounts, no authentication required
- **Behavioral Tracking**: None - no tracking of user interactions or property views
- **GDPR Scope**: Minimal - only server logs for operational purposes
- **Third-Party Data**: Land Registry, ScanSan API, BoE - ensure compliance with their terms of use

### Model Transparency

- **Approach**: Summary-level explanation of methodology
- **What to expose**:
  - High-level description of RCK + ensemble approach
  - Explanation of what confidence scores mean
  - General description of data sources
- **What to keep internal**:
  - Exact feature weights and model parameters
  - Proprietary signal generation logic
  - Training data specifics

### Liability & Disclaimers

- **Disclaimer Style**: Minimal, non-intrusive footer text
- **Required Text**: "For informational purposes only. Not financial advice. Model predictions involve uncertainty."
- **Accuracy Disclosure**: Display confidence intervals; don't hide uncertainty

### Technical Constraints

- **API Access**: Open/public with IP-based rate limiting to prevent abuse
- **Data Freshness**: Quarterly updates aligned with Land Registry releases
- **Uptime**: Best-effort; no SLA commitments

### Risk Mitigations

| Risk | Mitigation |
|------|------------|
| User misinterprets signal as advice | Footer disclaimer + confidence intervals always shown |
| Model accuracy degrades over time | Quarterly retraining with validation checks |
| Data source becomes unavailable | Document dependencies; have fallback data sources identified |
| Abuse/scraping of API | IP-based rate limiting |

## Innovation & Novel Patterns

### Detected Innovation Areas

**1. Epidemiological Framework for Real Estate (Primary Innovation)**
- First known application of SIR compartment models to property market dynamics
- "Gentrification R₀" - measuring price increase transmission between neighboring areas
- Compartment classification: Susceptible (pre-growth) → Infected (active growth) → Recovered (peaked)
- Transition probability modeling for predicting when areas will "heat up"

**2. Cross-Disciplinary Methodology Fusion**
- Geostatistics (Regression-Cokriging) for spatial correlation
- Machine Learning (XGBoost) for non-linear feature interactions
- Epidemiology (SIR/R₀) for market dynamics interpretation
- Novel ensemble combining all three paradigms

**3. Super-Spreader Location Concept**
- Weighting predictions by "transmission potential" rather than pure Euclidean distance
- High-footfall corners, media-featured properties, and new developments as price transmission nodes

### Market Context & Competitive Landscape

- **Existing tools**: Zoopla, Rightmove, PropertyData provide valuations but use traditional comparables or hedonic models
- **Gap**: No mainstream tool applies epidemiological dynamics to predict *when* areas will appreciate
- **Differentiation**: The SIR overlay provides a "timing edge" - not just "is this undervalued?" but "is this about to heat up?"

### Validation Approach

- Backtest epidemiological overlay against pure RCK+ensemble baseline
- Compare prediction accuracy with and without compartment features
- Measure whether transition_prob predictions correlate with actual future price movements
- Spatial CV and temporal CV to ensure generalization

### Risk Mitigation

| Risk | Status |
|------|--------|
| Epi model adds no predictive value | **Accepted** - will implement regardless of validation results |
| Concept is descriptive but not predictive | Backtesting will reveal; no fallback planned |
| Overfitting to historical patterns | Regularization + cross-validation |
| Market regime changes invalidate model | Rolling re-estimation with macro variables |

**Note**: No explicit fallback if epidemiological layer underperforms. The innovation is integral to the product vision.

## Web App + API Specific Requirements

### Project-Type Overview

Hybrid application consisting of:
- **Frontend**: Single Page Application (SPA) serving an interactive map dashboard
- **Backend**: RESTful API providing prediction endpoints for both the SPA and third-party consumers

### Web Application Requirements

| Aspect | Requirement |
|--------|-------------|
| Architecture | SPA (React, Vue, or similar) |
| Browser Support | Modern browsers only (Chrome, Firefox, Safari, Edge - latest 2 versions) |
| SEO | Not required - dashboard is the product, not content pages |
| Real-time Updates | Not required - quarterly data refresh cycle |
| Accessibility | Best-effort WCAG compliance (semantic HTML, keyboard navigation, alt text) |
| Responsive Design | Desktop-first; tablet acceptable; mobile not prioritized |

### Technical Architecture Considerations

**Frontend Stack Recommendations:**
- SPA framework (React/Vue/Svelte)
- Map library: Leaflet, Mapbox GL, or Kepler.gl for interactive visualization
- State management for LSOA data caching
- Client-side filtering/sorting for comparison views

**Backend Stack Recommendations:**
- Python API (FastAPI or Flask) aligned with model training pipeline
- PostGIS or GeoParquet for spatial data storage
- Pre-computed prediction grid (updated quarterly) for fast map rendering
- On-demand `/predict` endpoint for custom queries

### API Specification

**Endpoints:**

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/predict` | GET/POST | Single property prediction |
| `/predict/batch` | POST | Batch predictions (up to 100 properties) |
| `/lsoa/{lsoa_code}` | GET | Pre-computed LSOA summary (price, yield, signal, compartment) |
| `/map/tiles` | GET | GeoJSON or vector tiles for map rendering |
| `/health` | GET | Service health check |

**Data Format:** JSON only (GeoJSON for spatial responses)

**Rate Limiting:** 100 requests/minute per IP address

**Versioning:** None initially (breaking changes will be communicated via changelog)

**Authentication:** None required (public API)

### Error Handling

| HTTP Code | Meaning |
|-----------|---------|
| 200 | Success |
| 400 | Invalid request (bad coordinates, missing params) |
| 404 | LSOA not found |
| 429 | Rate limit exceeded |
| 500 | Server error |

### Implementation Considerations

- **Quarterly Update Pipeline**: Automated data ingestion → model retrain → validation → deployment
- **Map Performance**: Pre-render LSOA polygons with predictions; lazy-load details on click
- **Caching**: CDN for static map tiles; in-memory cache for frequent LSOA lookups
- **Monitoring**: Track API latency, error rates, rate limit hits

## Project Scoping & Phased Development

### MVP Strategy & Philosophy

**MVP Approach:** Problem-Solving MVP
- Primary goal: Prove the RCK + epidemiological ensemble model delivers accurate, useful predictions
- Secondary goal: Provide a functional interface for users to explore predictions
- Success = model validation, not user growth or revenue

**Revised Business Success Metrics:**

| Timeframe | Success Metric |
|-----------|----------------|
| 3 months | Model validated: MAE <£50k, beats all baselines by 10%+, 80% coverage calibration |
| 6 months | MVP live with 10+ beta users providing feedback on usefulness |
| 12 months | Demonstrated prediction accuracy over multiple quarters; community/word-of-mouth growth |

### MVP Feature Set (Phase 1)

**Core User Journey Supported:** Sarah (retail investor) - discovery to decision

**Must-Have Capabilities:**

| Capability | Rationale |
|------------|-----------|
| RCK + XGBoost ensemble model | Core prediction engine |
| SIR compartment classification | Integral innovation - no fallback |
| Interactive map with LSOA coloring | Minimum viable interface |
| Click-to-view LSOA details | Price, yield, signal, confidence |
| `/predict` API endpoint | Single property queries |
| `/lsoa/{code}` endpoint | Pre-computed summaries |
| Confidence intervals | Trust through transparency |
| Footer disclaimer | Legal protection |

**Explicitly Deferred:**

| Capability | Reason |
|------------|--------|
| Batch API (`/predict/batch`) | Power user feature - Phase 2 |
| Comparison view | Enhancement - Phase 2 |
| Bookmarks/alerts | Requires user accounts - removed |
| Natural language explanations | Polish - Phase 2 |
| Admin dashboard | Internal tooling - can use scripts initially |
| Webhooks | No third-party integrations in MVP |

### Post-MVP Features

**Phase 2 (Growth):**
- Batch prediction API for professional users
- Comparison view (multiple LSOAs side-by-side)
- Enhanced signal explanations (why is this area heating up?)
- Historical accuracy dashboard (model track record)
- Admin dashboard for data pipeline monitoring
- Additional data layers (flood risk, amenity density)

**Phase 3 (Expansion):**
- Geographic expansion beyond London
- Rental yield predictions
- Natural language market summaries
- Public API documentation for third-party integration
- Mobile-responsive improvements

### Risk Mitigation Strategy

**Technical Risks:**

| Risk | Mitigation |
|------|------------|
| Model doesn't beat baselines | Rigorous backtesting before launch; iterate on feature engineering |
| Epi layer adds no value | Accept this risk - ship anyway, measure in production |
| Quarterly data too stale | Monitor user feedback; consider more frequent updates if critical |
| Map performance issues | Pre-compute LSOA predictions; lazy-load details |

**Market Risks:**

| Risk | Mitigation |
|------|------------|
| Users don't trust the model | Show confidence intervals; publish methodology summary |
| No organic discovery | Share in property investment communities; target early adopters |
| Competitors copy approach | First-mover advantage; iterate faster based on feedback |

**Resource Risks:**

| Risk | Mitigation |
|------|------------|
| Solo developer bandwidth | MVP-first mentality; defer all non-essential features |
| Data source costs | Start with free/low-cost sources (Land Registry, OSM); ScanSan if budget allows |
| Hosting costs | Static frontend + serverless API; scale only if needed |

### Minimum Viable Team

- **MVP**: 1 person (you) - model development, basic frontend, API
- **Phase 2**: Consider adding frontend help if map UX needs polish

## Functional Requirements

### Property Valuation

- **FR1**: Users can request a property valuation by providing latitude, longitude, and property features
- **FR2**: Users can view a predicted price with confidence interval for any queryable location
- **FR3**: Users can see the prediction confidence score (0-1) for any valuation
- **FR4**: System can generate predictions using the RCK + XGBoost ensemble model
- **FR5**: System can calculate kriging variance to produce confidence intervals

### Market Analysis

- **FR6**: Users can view the SIR compartment classification (Susceptible/Infected/Recovered) for any LSOA
- **FR7**: Users can view the transition probability (S→I) for any LSOA
- **FR8**: Users can view the current yield estimate for any LSOA
- **FR9**: Users can view an investment signal (BUY/HOLD/AVOID/SELL/STRONG_BUY) for any LSOA
- **FR10**: Users can view the anomaly score (actual vs predicted deviation) for any LSOA
- **FR11**: System can classify LSOAs into SIR compartments based on market dynamics

### Map Visualization

- **FR12**: Users can view an interactive map of London showing all LSOAs
- **FR13**: Users can see LSOAs color-coded by market heat (price growth rate)
- **FR14**: Users can click on any LSOA to view detailed predictions and metrics
- **FR15**: Users can zoom and pan the map to explore different areas
- **FR16**: Users can see LSOA boundaries clearly delineated on the map

### API Access

- **FR17**: External consumers can request single property predictions via `/predict` endpoint
- **FR18**: External consumers can retrieve pre-computed LSOA summaries via `/lsoa/{code}` endpoint
- **FR19**: External consumers can retrieve map tile data via `/map/tiles` endpoint
- **FR20**: External consumers can check service availability via `/health` endpoint
- **FR21**: System enforces rate limiting (100 requests/minute per IP)
- **FR22**: System returns structured JSON error responses with appropriate HTTP codes

### Data Management

- **FR23**: System can ingest new Land Registry transaction data quarterly
- **FR24**: System can retrain the prediction model with updated data
- **FR25**: System can validate new model against baseline metrics before deployment
- **FR26**: System can store pre-computed predictions for all London LSOAs

### Transparency & Trust

- **FR27**: Users can view a summary of the prediction methodology
- **FR28**: Users can see confidence intervals displayed with every prediction
- **FR29**: Users can see a disclaimer stating predictions are for informational purposes only
- **FR30**: Users can understand why confidence is low when predictions have high uncertainty

## Non-Functional Requirements

### Performance

| Requirement | Target | Rationale |
|-------------|--------|-----------|
| **NFR1**: API response time (`/predict`) | < 2 seconds | User expectation for interactive queries |
| **NFR2**: API response time (`/lsoa/{code}`) | < 500ms | Pre-computed data should be fast |
| **NFR3**: Map initial load time | < 5 seconds | First impression matters |
| **NFR4**: Map interaction latency (pan/zoom) | < 100ms | Smooth exploration experience |
| **NFR5**: LSOA detail popup load | < 1 second | Click-to-view should feel instant |

### Data Quality & Accuracy

| Requirement | Target | Rationale |
|-------------|--------|-----------|
| **NFR6**: Prediction accuracy (MAE) | < £50,000 | Core success metric |
| **NFR7**: Prediction interval coverage | 80% calibration | Trust through honest uncertainty |
| **NFR8**: Baseline improvement | > 10% MAE improvement over best baseline | Prove the approach works |
| **NFR9**: Spatial generalization | Model performs on held-out regions | Not just memorizing training data |
| **NFR10**: Temporal generalization | Model trained on past predicts future | Not just fitting historical patterns |
| **NFR11**: Data freshness | Quarterly updates within 2 weeks of Land Registry release | Reasonably current predictions |

### Integration

| Requirement | Target | Rationale |
|-------------|--------|-----------|
| **NFR12**: Land Registry data ingestion | Automated quarterly pipeline | Core data source reliability |
| **NFR13**: External API fallback | Graceful degradation if ScanSan unavailable | Don't break if dependency fails |
| **NFR14**: Data format compliance | Valid GeoJSON for spatial responses | Interoperability with map libraries |

### Security (Minimal)

| Requirement | Target | Rationale |
|-------------|--------|-----------|
| **NFR15**: Rate limiting | 100 req/min per IP, enforced | Prevent abuse/scraping |
| **NFR16**: No PII storage | Server logs only, no user tracking | GDPR simplicity |
| **NFR17**: HTTPS only | All traffic encrypted in transit | Basic security hygiene |

### Accessibility (Best-Effort)

| Requirement | Target | Rationale |
|-------------|--------|-----------|
| **NFR18**: Keyboard navigation | Map and controls usable without mouse | Basic accessibility |
| **NFR19**: Color contrast | WCAG AA for text elements | Readability |
| **NFR20**: Screen reader basics | Alt text for key elements | Minimal assistive tech support |


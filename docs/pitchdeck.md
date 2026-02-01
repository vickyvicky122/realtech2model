# RealTech2 Pitch Deck

## Spatio-Temporal Housing Market Intelligence for London

---

## The Problem

### Property investment decisions are made with incomplete information

- **£1.5 trillion** residential property market in London alone
- Investors rely on outdated data and gut instinct
- No way to identify emerging neighborhoods before prices spike
- Traditional valuations miss spatial contagion effects
- Confidence intervals rarely provided, leading to false precision

### Current solutions fall short

| Approach | Limitation |
|----------|------------|
| Rightmove/Zoopla | Historical prices only, no predictions |
| Estate agents | Biased, localized knowledge |
| Traditional AVMs | Point estimates, no uncertainty quantification |
| Academic research | Not actionable, years out of date |

---

## Our Solution

### AI-Powered Property Market Intelligence

**RealTech2** combines machine learning with epidemiological models to predict property prices and identify investment opportunities across 5,800+ London neighborhoods.

#### Key Features

1. **Price Predictions with Confidence Intervals**
   - Know not just the predicted price, but how confident we are
   - 80% coverage intervals for risk assessment

2. **SIR Market Dynamics Model**
   - Susceptible → Infected → Recovered compartments
   - Identifies areas about to experience growth "contagion"
   - Transition probabilities for timing investments

3. **Investment Signals**
   - STRONG_BUY / BUY / HOLD / AVOID / SELL
   - Algorithmic reasoning for each recommendation

4. **Interactive Map Visualization**
   - Heat map of 5,800+ LSOAs (Lower Super Output Areas)
   - Click any area for detailed metrics

---

## How It Works

### Data Pipeline

```
Land Registry Data (900K+ transactions)
         ↓
    Geocoding (Postcode → LSOA)
         ↓
    Feature Engineering
    ├── Hedonic features (property type, tenure)
    ├── Temporal features (seasonality, trends)
    └── Spatial features (neighborhood effects)
         ↓
    ML Ensemble Model
    ├── XGBoost (non-linear patterns)
    └── Spatial Model (location effects)
         ↓
    SIR Classifier (market dynamics)
         ↓
    Investment Signals + API
```

### The Science

**Ensemble Model Performance:**
- R² = 0.93 on training data
- Spatial cross-validation across London boroughs
- Confidence intervals calibrated for 80% coverage

**SIR Epidemiological Model:**
- Models gentrification as "contagious" spread
- Transition probabilities predict which areas will grow next
- Based on academic research in urban economics

---

## Technology Stack

### Modern, Scalable Architecture

| Layer | Technology |
|-------|------------|
| **Frontend** | React + TypeScript + Mapbox GL |
| **API** | FastAPI + Python 3.11 |
| **ML Pipeline** | XGBoost + Custom Spatial Models |
| **Database** | PostgreSQL + DuckDB (analytics) |
| **Caching** | Redis |
| **Infrastructure** | Docker Compose (dev) / Kubernetes (prod) |

### Key Technical Differentiators

- **Real LSOA-level granularity** - 5,800+ micro-neighborhoods
- **Uncertainty quantification** - Not just predictions, but confidence
- **Sub-second API responses** - Cached tile data for smooth UX
- **Extensible ML pipeline** - Easy to add new features/models

---

## Product Demo

### Interactive Map View

The platform displays London LSOAs colored by market heat:

- **Green** = Undervalued / Opportunity
- **Yellow** = Fairly valued
- **Red** = Overheated / Expensive

### LSOA Detail Panel

Click any area to see:

| Metric | Description |
|--------|-------------|
| Predicted Price | ML model estimate |
| Confidence Interval | 80% coverage range |
| Confidence Score | Model certainty (0-100%) |
| Compartment | S/I/R classification |
| Transition Prob | Likelihood of growth |
| Yield Estimate | Rental return % |
| Anomaly Score | Price deviation |
| **Signal** | Investment recommendation |

---

## Market Opportunity

### Target Customers

1. **Property Investors** (Primary)
   - Buy-to-let landlords
   - Property development companies
   - REITs and institutional investors

2. **Financial Services** (Secondary)
   - Mortgage lenders (risk assessment)
   - Insurance companies (portfolio analysis)
   - Wealth managers (alternative assets)

3. **PropTech Platforms** (API)
   - Property portals seeking differentiation
   - Investment platforms needing valuations

### Market Size

| Segment | TAM |
|---------|-----|
| UK PropTech | £12B by 2030 |
| Property Data & Analytics | £2.4B |
| Automated Valuation Models | £800M |

---

## Business Model

### Revenue Streams

#### 1. SaaS Subscriptions

| Tier | Price | Features |
|------|-------|----------|
| **Starter** | £49/mo | 100 LSOA lookups, basic signals |
| **Professional** | £199/mo | Unlimited lookups, API access, alerts |
| **Enterprise** | Custom | White-label, bulk data, custom models |

#### 2. API Access

- Pay-per-query pricing for integrations
- Volume discounts for high-usage customers

#### 3. Data Licensing

- Quarterly prediction datasets
- Historical trend analysis
- Custom geographic coverage

### Unit Economics (Target)

- CAC: £150 (digital marketing)
- LTV: £1,800 (18-month avg retention)
- LTV:CAC ratio: 12:1

---

## Competitive Landscape

### How We Compare

| Feature | RealTech2 | Zoopla | PriceHubble | Hometrack |
|---------|-----------|--------|-------------|-----------|
| Price Predictions | ✅ | ❌ | ✅ | ✅ |
| Confidence Intervals | ✅ | ❌ | ❌ | ❌ |
| Investment Signals | ✅ | ❌ | ❌ | ❌ |
| SIR Dynamics | ✅ | ❌ | ❌ | ❌ |
| LSOA Granularity | ✅ | ❌ | Partial | ✅ |
| API Access | ✅ | Limited | ✅ | ✅ |
| Transparent ML | ✅ | N/A | ❌ | ❌ |

### Our Moat

1. **Unique methodology** - SIR model for market dynamics
2. **Uncertainty quantification** - Confidence intervals others don't provide
3. **Granular geography** - 5,800+ LSOAs vs postcode-level
4. **Open approach** - Explainable AI, not black box

---

## Traction & Roadmap

### Current Status (MVP)

- ✅ Core ML pipeline operational
- ✅ 125K+ transactions processed
- ✅ 5,800+ LSOAs with predictions
- ✅ Interactive map visualization
- ✅ REST API with sub-second response

### Roadmap

| Quarter | Milestone |
|---------|-----------|
| **Q1 2026** | Beta launch, 10 pilot customers |
| **Q2 2026** | Historical data (5 years), temporal trends |
| **Q3 2026** | Alerting system, mobile app |
| **Q4 2026** | Expand to Manchester, Birmingham |
| **2027** | B2B API partnerships, Series A |

---

## Team

### Founders

*[Add team member bios here]*

### Advisors

*[Add advisor information here]*

### Looking For

- **Technical Co-founder** - ML/Data Engineering background
- **Commercial Lead** - PropTech/FinTech sales experience
- **Advisors** - Property industry connections

---

## The Ask

### Seed Round: £500K

#### Use of Funds

| Category | Allocation | Purpose |
|----------|------------|---------|
| **Engineering** | 50% | Scale infrastructure, expand ML capabilities |
| **Data** | 20% | Historical data acquisition, new sources |
| **Sales & Marketing** | 20% | Beta customer acquisition |
| **Operations** | 10% | Legal, compliance, overhead |

#### Milestones (12 months)

- 50 paying customers
- £15K MRR
- Expand to 3 UK cities
- Series A readiness

---

## Why Now?

1. **Data availability** - Land Registry now fully open
2. **ML maturity** - XGBoost/ensemble methods proven
3. **Market timing** - Post-pandemic property market flux
4. **PropTech growth** - Sector investment at all-time high
5. **Regulatory tailwinds** - Transparency requirements increasing

---

## Contact

**RealTech2**

*Spatio-Temporal Housing Market Intelligence*

- Website: [Coming Soon]
- Email: [Contact Email]
- GitHub: [Repository Link]

---

*This pitch deck was generated for RealTech2, a spatio-temporal housing market analysis platform for London.*

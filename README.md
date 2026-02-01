# realtech2

Spatio-temporal housing market analysis platform for London, providing property valuation and market dynamics visualization.

## Tech Stack

- **Backend**: FastAPI + SQLAlchemy 2.0 + Alembic + Redis + Prometheus
- **Frontend**: Vite + React + TypeScript + TailwindCSS 4.x
- **ML Pipeline**: Python + XGBoost + scikit-learn + DuckDB + GeoParquet
- **Infrastructure**: Docker Compose + PostgreSQL 16 + Redis 7

## Prerequisites

- Docker and Docker Compose
- Node.js 20+ (for local frontend development)
- Python 3.11+ (for local backend/ML development)
- Mapbox API token (for map visualization)

## Quick Start

1. Clone the repository:
   ```bash
   git clone <repository-url>
   cd realtech2
   ```

2. Copy environment files:
   ```bash
   cp .env.example .env
   cp api/.env.example api/.env
   cp web/.env.example web/.env
   ```

3. Add your Mapbox token to `web/.env`:
   ```
   VITE_MAPBOX_TOKEN=your_mapbox_token_here
   ```

4. Start all services:
   ```bash
   docker compose up -d
   ```

5. Access the application:
   - Frontend: http://localhost:5173
   - API: http://localhost:8000
   - API Docs: http://localhost:8000/docs

## Project Structure

```
realtech2/
├── api/                    # FastAPI backend
│   ├── src/
│   │   ├── api/           # API routes
│   │   ├── core/          # Configuration, logging, Redis
│   │   ├── models/        # SQLAlchemy models
│   │   ├── services/      # Business logic
│   │   └── ml/            # ML model integration
│   ├── alembic/           # Database migrations
│   └── Dockerfile
├── web/                    # React frontend
│   ├── src/
│   └── Dockerfile
├── ml/                     # ML training pipeline
│   └── src/
├── docker-compose.yml
└── docs/                   # Project documentation
    ├── planning-artifacts/
    └── implementation-artifacts/
```

## Development

### Backend (API)

```bash
cd api
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
uvicorn src.main:app --reload
```

### Frontend (Web)

```bash
cd web
npm install
npm run dev
```

### ML Pipeline

```bash
cd ml
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

## Services

| Service    | Port | Description                    |
|------------|------|--------------------------------|
| api        | 8000 | FastAPI backend                |
| web        | 5173 | Vite React dev server          |
| postgres   | 5432 | PostgreSQL database            |
| redis      | 6379 | Redis cache                    |

## Environment Variables

### API (`api/.env`)
- `POSTGRES_HOST`, `POSTGRES_PORT`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB`
- `REDIS_HOST`, `REDIS_PORT`
- `LOG_LEVEL`, `LOG_FORMAT`

### Web (`web/.env`)
- `VITE_API_URL` - Backend API URL
- `VITE_MAPBOX_TOKEN` - Mapbox access token

## License

Proprietary - All rights reserved

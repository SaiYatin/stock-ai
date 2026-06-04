# Stock-AI 📈

Pipeline-oriented financial intelligence platform for Indian stock markets (NSE/BSE).

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    Frontend (React + Vite)                   │
│  Dashboard │ Portfolio │ Analytics │ Recommendations         │
└──────────────────────────┬──────────────────────────────────┘
                           │ REST API
┌──────────────────────────┴──────────────────────────────────┐
│                    FastAPI Backend                            │
│  ┌─────────┐  ┌───────────┐  ┌──────────┐  ┌────────────┐  │
│  │ Stocks  │  │ Portfolio │  │Analytics │  │Recommend.  │  │
│  │   API   │  │    API    │  │   API    │  │    API     │  │
│  └────┬────┘  └─────┬─────┘  └────┬─────┘  └─────┬──────┘  │
│       └─────────────┼─────────────┼───────────────┘         │
│              Service Layer (Business Logic)                   │
│       ┌─────────────┼─────────────┼───────────────┐         │
│  ┌────┴────┐  ┌─────┴─────┐  ┌───┴────┐  ┌──────┴──────┐  │
│  │Pipeline │  │  Celery   │  │Workers │  │    AI       │  │
│  │ Engine  │  │   Beat    │  │        │  │  Factors    │  │
│  └────┬────┘  └─────┬─────┘  └───┬────┘  └─────────────┘  │
└───────┼─────────────┼────────────┼──────────────────────────┘
        │             │            │
   ┌────┴────┐   ┌────┴────┐   ┌──┴───┐
   │PostgreSQL│   │  Redis  │   │yfinance│
   │  (data)  │   │(broker) │   │ (free) │
   └──────────┘   └─────────┘   └────────┘
```

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend | React 18 + TypeScript + Vite |
| API | FastAPI (Python 3.11+) |
| Database | PostgreSQL 16 |
| ORM | SQLAlchemy 2.0 (async) |
| Migrations | Alembic |
| Task Queue | Celery + Redis |
| Market Data | yfinance (free) |
| Charts | Recharts |

## Quick Start

### Prerequisites

- Python 3.11+
- Node.js 18+
- Docker Desktop

### Setup

```bash
# 1. Clone and enter the project
cd stock-ai

# 2. Create Python virtual environment
python -m venv .venv
.venv\Scripts\activate   # Windows

# 3. Install Python dependencies
pip install -e ".[dev]"

# 4. Install frontend dependencies
cd frontends && npm install && cd ..

# 5. Run first-time setup (starts Docker, runs migrations, seeds data)
python scripts/setup.py
```

### Development

```powershell
# Start all services (Docker, FastAPI, Celery, Vite)
.\scripts\dev.ps1
```

Or start services individually:

```bash
# Terminal 1: Infrastructure
docker compose -f docker/docker-compose.yml up -d

# Terminal 2: Backend API
uvicorn backend.main:app --reload --port 8000

# Terminal 3: Celery worker
celery -A backend.workers.celery_app worker --loglevel=info --pool=solo

# Terminal 4: Celery beat (scheduler)
celery -A backend.workers.celery_app beat --loglevel=info

# Terminal 5: Frontend
cd frontends && npm run dev
```

### Access Points

| Service | URL |
|---------|-----|
| Frontend | http://localhost:5173 |
| API | http://localhost:8000 |
| API Docs (Swagger) | http://localhost:8000/docs |
| API Docs (ReDoc) | http://localhost:8000/redoc |

## Project Structure

```
stock-ai/
├── backend/
│   ├── ai/                 # Deterministic recommendation factors
│   ├── api/                # FastAPI route handlers
│   ├── migrations/         # Alembic database migrations
│   ├── models/             # SQLAlchemy ORM models + Pydantic schemas
│   ├── pipelines/          # Data processing pipelines
│   ├── services/           # Business logic layer
│   ├── workers/            # Celery tasks and configuration
│   ├── config.py           # Centralized settings
│   ├── database.py         # Database engine and session
│   └── main.py             # FastAPI application factory
├── frontends/              # React + Vite frontend
├── docker/                 # Docker compose for infra
├── scripts/                # Setup and dev scripts
├── data/                   # Data files (gitignored)
├── docs/                   # Documentation
└── notebooks/              # Jupyter notebooks
```

## Data Pipelines

| Pipeline | Purpose | Trigger |
|----------|---------|---------|
| Market Data | Fetch OHLCV prices from yfinance | Every 30 min / manual |
| Portfolio Analytics | Recompute portfolio metrics | Every hour / on transaction |
| Recommendations | Generate deterministic signals | Daily 4 PM IST / manual |

## License

Private — All rights reserved.

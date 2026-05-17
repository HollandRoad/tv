# TV Rights Monitor

A web application for TV rights owners to monitor broadcast compliance. Ingests EPG schedule data from TVmaze, matches broadcasts against your rights catalog, and flags violations.

## Stack

- **Backend**: FastAPI + SQLAlchemy (async) + Alembic + PostgreSQL 16
- **Frontend**: React 18 + Vite + Tailwind CSS + React Query
- **EPG data**: TVmaze public API (free, no auth)
- **Scheduling**: APScheduler (daily EPG fetch at 06:00 UTC)
- **Matching**: rapidfuzz fuzzy title matching

## Quick start

### Prerequisites

- Docker & Docker Compose

### 1. Clone and configure

```bash
cp .env.example .env
```

The defaults work out of the box for local development.

### 2. Start all services

```bash
docker compose up --build
```

This starts:
- PostgreSQL on port `5432`
- FastAPI backend on `http://localhost:8000`
- React frontend on `http://localhost:5173`

On first start the backend automatically runs Alembic migrations and seeds the Titanic program.

### 3. Open the app

Visit [http://localhost:5173](http://localhost:5173)

## Triggering ingestion

### Via the UI

Click **Run Ingestion** on the Dashboard. This fetches today's EPG schedule from TVmaze for all configured countries (FR, GB, US, BE, CH by default) and runs compliance checks.

### Via API

```bash
curl -X POST http://localhost:8000/api/ingest/run
```

Check ingestion status:

```bash
curl http://localhost:8000/api/ingest/status
```

### Automatic schedule

The scheduler runs ingestion every day at **06:00 UTC** automatically.

## API reference

Full interactive docs available at [http://localhost:8000/docs](http://localhost:8000/docs).

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/programs` | List all programs |
| POST | `/api/programs` | Create a program |
| PUT | `/api/programs/{id}` | Update a program |
| DELETE | `/api/programs/{id}` | Delete a program |
| GET | `/api/broadcasts` | List broadcasts (filterable) |
| GET | `/api/violations` | List violations (filterable) |
| PATCH | `/api/violations/{id}` | Update violation status |
| POST | `/api/ingest/run` | Trigger EPG ingestion |
| GET | `/api/stats` | Dashboard statistics |

## Environment variables

| Variable | Default | Description |
|----------|---------|-------------|
| `DATABASE_URL` | `postgresql+asyncpg://postgres:postgres@db:5432/tv_rights` | PostgreSQL connection string |
| `TVMAZE_COUNTRIES` | `FR,GB,US,BE,CH` | Comma-separated ISO country codes to ingest |
| `INGEST_SCHEDULE_HOUR` | `6` | UTC hour for daily ingestion |
| `FUZZY_MATCH_THRESHOLD` | `85` | Minimum fuzzy match score (0-100) |

## Violation types

| Type | Trigger |
|------|---------|
| `unauthorized_channel` | Broadcast on a channel not in `allowed_channels` |
| `unauthorized_platform_type` | Broadcast on SVOD/AVOD/FVOD when not permitted |
| `max_diffusions_exceeded` | Total broadcasts exceed `max_diffusions` |
| `outside_contract_window` | Broadcast before `contract_start` or after `contract_end` |
| `unauthorized_country` | Broadcast in a country not in `allowed_countries` |

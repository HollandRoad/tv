# TV Rights Monitor — Claude Code Project Prompt

## Project overview

Build a web application called **TV Rights Monitor** for a TV rights owner who sells programs to broadcasters (TV channels, SVOD, AVOD, FVOD platforms). The app must:

1. Store a catalog of programs with their contract terms (permitted channels, distribution types, number of allowed diffusions, geographic scope, date windows).
2. Ingest broadcast schedule data from external sources (EPG APIs, web scraping).
3. Match detected broadcasts against the rights catalog.
4. Flag violations and display them in a dashboard.

This is version 1 (MVP). Keep it simple and extensible.

---

## Tech stack

- **Backend**: FastAPI (Python 3.12+)
- **Database**: PostgreSQL 16 via SQLAlchemy (async) + Alembic for migrations
- **Frontend**: React 18 + Vite + Tailwind CSS v3
- **EPG data source (MVP)**: TVmaze public API (`https://api.tvmaze.com`) — free, no auth required, covers many international channels including French ones
- **Task scheduling**: APScheduler (lightweight, no Celery needed for MVP)
- **Title matching**: `rapidfuzz` library (fuzzy string matching)
- **Environment**: `python-dotenv`, Docker Compose for local dev

---

## Project structure

```
tv-rights-monitor/
├── backend/
│   ├── app/
│   │   ├── main.py               # FastAPI app factory
│   │   ├── config.py             # Settings (pydantic-settings)
│   │   ├── database.py           # SQLAlchemy async engine + session
│   │   ├── models/
│   │   │   ├── program.py        # Program + contract terms ORM models
│   │   │   ├── broadcast.py      # Detected broadcast ORM model
│   │   │   └── violation.py      # Violation ORM model
│   │   ├── schemas/
│   │   │   ├── program.py        # Pydantic schemas for Program
│   │   │   ├── broadcast.py      # Pydantic schemas for Broadcast
│   │   │   └── violation.py      # Pydantic schemas for Violation
│   │   ├── routers/
│   │   │   ├── programs.py       # CRUD endpoints for programs/contracts
│   │   │   ├── broadcasts.py     # Broadcast log endpoints
│   │   │   ├── violations.py     # Violation endpoints
│   │   │   └── ingest.py         # Trigger ingestion manually
│   │   ├── services/
│   │   │   ├── epg.py            # TVmaze API client
│   │   │   ├── matcher.py        # Fuzzy title matching logic
│   │   │   ├── compliance.py     # Contract compliance checker
│   │   │   └── scheduler.py     # APScheduler daily EPG fetch
│   │   └── alembic/             # DB migrations
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── App.tsx
│   │   ├── pages/
│   │   │   ├── Dashboard.tsx     # Overview: catalog + recent violations
│   │   │   ├── Programs.tsx      # Program catalog + add/edit form
│   │   │   ├── Broadcasts.tsx    # Broadcast log with filters
│   │   │   └── Violations.tsx    # Violations list with status
│   │   ├── components/
│   │   │   ├── ProgramCard.tsx
│   │   │   ├── ViolationBadge.tsx
│   │   │   └── StatusPill.tsx
│   │   └── api/
│   │       └── client.ts         # Axios API client
│   ├── package.json
│   └── Dockerfile
├── docker-compose.yml
├── .env.example
└── README.md
```

---

## Data models

### Program (the rights catalog)

```python
class Program(Base):
    __tablename__ = "programs"

    id: int (PK, autoincrement)
    title: str                          # Canonical title, e.g. "Titanic"
    type: str                           # "movie" | "series" | "documentary"
    created_at: datetime
    updated_at: datetime

    # Contract terms (one-to-one for MVP, normalize later)
    allowed_channels: list[str]         # JSON array, e.g. ["TF1", "M6"]
    allowed_svod: bool                  # True = SVOD authorized
    allowed_avod: bool                  # True = AVOD authorized
    allowed_fvod: bool                  # True = FVOD authorized
    allowed_countries: list[str]        # JSON array of ISO country codes, e.g. ["FR", "BE"]
    max_diffusions: int | None          # Max number of broadcasts allowed (None = unlimited)
    contract_start: date | None
    contract_end: date | None
    notes: str | None
```

### Broadcast (detected on EPG or platform)

```python
class Broadcast(Base):
    __tablename__ = "broadcasts"

    id: int (PK)
    program_id: int | None (FK → programs.id, nullable if not matched)
    raw_title: str                      # Title as seen in EPG data
    channel: str                        # e.g. "TF1"
    platform_type: str                  # "tv" | "svod" | "avod" | "fvod"
    country: str                        # ISO country code
    air_date: date
    air_time: time | None
    source: str                         # e.g. "tvmaze" | "manual"
    matched: bool                       # Whether matched to a program
    match_score: float | None           # Fuzzy match confidence 0-1
    ingested_at: datetime
```

### Violation

```python
class Violation(Base):
    __tablename__ = "violations"

    id: int (PK)
    program_id: int (FK → programs.id)
    broadcast_id: int (FK → broadcasts.id)
    violation_type: str                 # See below
    description: str
    detected_at: datetime
    status: str                         # "open" | "acknowledged" | "resolved"
    notes: str | None
```

**Violation types** (use these exact string values):
- `"unauthorized_channel"` — broadcast on a channel not in `allowed_channels`
- `"unauthorized_platform_type"` — e.g. broadcast on AVOD when `allowed_avod = False`
- `"max_diffusions_exceeded"` — total broadcasts for this program exceed `max_diffusions`
- `"outside_contract_window"` — broadcast before `contract_start` or after `contract_end`
- `"unauthorized_country"` — broadcast in a country not in `allowed_countries`

---

## Seed data (insert on startup if DB is empty)

```python
SEED_PROGRAMS = [
    {
        "title": "Titanic",
        "type": "movie",
        "allowed_channels": ["TF1"],
        "allowed_svod": True,
        "allowed_avod": False,
        "allowed_fvod": False,
        "allowed_countries": ["FR", "BE", "CH"],
        "max_diffusions": 3,
        "contract_start": "2024-01-01",
        "contract_end": "2026-12-31",
        "notes": "James Cameron, 1997. TF1 broadcast rights only."
    }
]
```

---

## EPG ingestion service

### TVmaze API usage

Use the **TVmaze schedule endpoint** to fetch daily program grids:

```
GET https://api.tvmaze.com/schedule?country=FR&date=2025-01-15
```

Returns an array of schedule entries. Each entry has:
- `show.name` — program title
- `network.name` — channel name
- `airdate` — date string
- `airtime` — time string

### Ingestion flow (`services/epg.py` + `services/matcher.py`)

```
1. Fetch today's EPG for countries: FR, GB, US, BE, CH (one request each)
2. For each schedule entry:
   a. Try to match `show.name` against all `programs.title` in DB
      - Use rapidfuzz.fuzz.token_sort_ratio for fuzzy matching
      - Threshold: score >= 85 → matched, store match_score
   b. Create Broadcast record (matched or unmatched)
3. For each matched broadcast, run compliance check (services/compliance.py)
4. Persist all violations found
```

### Compliance checker (`services/compliance.py`)

```python
def check_broadcast(broadcast: Broadcast, program: Program) -> list[Violation]:
    violations = []

    # 1. Channel check (only for tv type)
    if broadcast.platform_type == "tv":
        if broadcast.channel not in program.allowed_channels:
            violations.append(Violation(type="unauthorized_channel", ...))

    # 2. Platform type check
    if broadcast.platform_type == "svod" and not program.allowed_svod:
        violations.append(...)
    if broadcast.platform_type == "avod" and not program.allowed_avod:
        violations.append(...)
    if broadcast.platform_type == "fvod" and not program.allowed_fvod:
        violations.append(...)

    # 3. Diffusion count check
    if program.max_diffusions is not None:
        count = count_broadcasts(program.id)   # query DB
        if count > program.max_diffusions:
            violations.append(...)

    # 4. Contract window check
    today = broadcast.air_date
    if program.contract_start and today < program.contract_start:
        violations.append(...)
    if program.contract_end and today > program.contract_end:
        violations.append(...)

    # 5. Country check
    if program.allowed_countries and broadcast.country not in program.allowed_countries:
        violations.append(...)

    return violations
```

---

## API endpoints

### Programs
| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/programs` | List all programs |
| GET | `/api/programs/{id}` | Get one program |
| POST | `/api/programs` | Create a program |
| PUT | `/api/programs/{id}` | Update a program |
| DELETE | `/api/programs/{id}` | Delete a program |

### Broadcasts
| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/broadcasts` | List broadcasts (filter: program_id, matched, date_from, date_to) |
| GET | `/api/broadcasts/{id}` | Get one broadcast |
| POST | `/api/broadcasts` | Add a manual broadcast entry |

### Violations
| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/violations` | List violations (filter: program_id, status, type) |
| GET | `/api/violations/{id}` | Get one violation |
| PATCH | `/api/violations/{id}` | Update status (acknowledge / resolve) |

### Ingestion
| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/ingest/run` | Manually trigger EPG fetch + compliance check |
| GET | `/api/ingest/status` | Last ingestion timestamp + counts |

### Dashboard stats
| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/stats` | Return: total programs, total broadcasts (7d), open violations, violations by type |

---

## Frontend pages

### Dashboard (`/`)
- Top KPI bar: Total programs / Broadcasts (7 days) / Open violations / Programs at risk
- Recent violations table (last 10, with status pill)
- A "Run ingestion" button that calls `POST /api/ingest/run`

### Programs (`/programs`)
- Table of all programs in catalog
- Columns: Title, Type, Channels, SVOD/AVOD/FVOD, Max diffusions, Diffusions used, Contract window, Status
- "Add program" button → modal form
- Click row → detail panel with full contract terms + broadcast history

### Broadcasts (`/broadcasts`)
- Filterable table: by program, date range, channel, matched/unmatched
- Shows match score for fuzzy matches
- Unmatched broadcasts highlighted in amber (potential unknown programs)

### Violations (`/violations`)
- Table with: Program, Broadcast date, Channel, Violation type, Status
- Filter by status and type
- Click → detail with "Acknowledge" / "Resolve" actions

---

## Scheduler

Use APScheduler `AsyncIOScheduler`. Schedule `ingest_epg_task()` to run every day at **06:00 UTC**.

Register on FastAPI startup:

```python
@asynccontextmanager
async def lifespan(app: FastAPI):
    scheduler.start()
    yield
    scheduler.shutdown()
```

---

## Environment variables (`.env.example`)

```
DATABASE_URL=postgresql+asyncpg://postgres:postgres@db:5432/tv_rights
POSTGRES_USER=postgres
POSTGRES_PASSWORD=postgres
POSTGRES_DB=tv_rights
TVMAZE_COUNTRIES=FR,GB,US,BE,CH
INGEST_SCHEDULE_HOUR=6
FUZZY_MATCH_THRESHOLD=85
```

---

## Docker Compose

```yaml
services:
  db:
    image: postgres:16
    environment:
      POSTGRES_USER, POSTGRES_PASSWORD, POSTGRES_DB from .env
    ports: ["5432:5432"]
    volumes: [postgres_data:/var/lib/postgresql/data]

  backend:
    build: ./backend
    ports: ["8000:8000"]
    depends_on: [db]
    env_file: .env
    command: uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

  frontend:
    build: ./frontend
    ports: ["5173:5173"]
    depends_on: [backend]
    command: npm run dev -- --host
```

---

## Implementation notes

1. **Use SQLAlchemy 2.0 async style** throughout (`async with session.begin()`).
2. **JSON columns** for `allowed_channels` and `allowed_countries` — use `sa.JSON` type.
3. **CORS**: enable for `http://localhost:5173` in FastAPI middleware.
4. **Error handling**: all API errors return `{"detail": "..."}` with appropriate HTTP status codes.
5. **Fuzzy matching**: use `rapidfuzz.fuzz.token_sort_ratio` (handles word order differences). Run against all programs in a single loop — DB size is small for MVP.
6. **Deduplication**: before inserting a broadcast, check if an identical record (same raw_title + channel + air_date) already exists. Skip if duplicate.
7. **Frontend**: use React Query (`@tanstack/react-query`) for data fetching. Use `react-router-dom` v6 for routing. Tailwind for styling — keep the design clean and professional (FT/WSJ-inspired aesthetic: light background, clear typography, minimal color).
8. **Seed data**: on backend startup, if `programs` table is empty, insert the Titanic seed record.
9. **README**: include setup instructions, how to run locally with Docker Compose, and how to trigger a manual ingestion.

---

## What to build first (implementation order)

1. Docker Compose + PostgreSQL setup
2. SQLAlchemy models + Alembic migrations
3. Seed data insertion
4. FastAPI app skeleton with CORS
5. Programs CRUD router + schemas
6. TVmaze EPG client (`services/epg.py`)
7. Fuzzy matcher (`services/matcher.py`)
8. Compliance checker (`services/compliance.py`)
9. Ingestion orchestrator + `/api/ingest/run` endpoint
10. Broadcasts + Violations routers
11. Dashboard stats endpoint
12. APScheduler integration
13. React frontend — routing + API client
14. Dashboard page
15. Programs page with modal form
16. Broadcasts page
17. Violations page
18. README

---

## Success criteria for MVP

- I can add the Titanic program with its contract terms via the UI.
- Running ingestion fetches TF1's schedule from TVmaze.
- If Titanic appears on TF1 more than 3 times, a `max_diffusions_exceeded` violation is created.
- If Titanic appears on any channel other than TF1, an `unauthorized_channel` violation is created.
- If Titanic appears on an AVOD platform, an `unauthorized_platform_type` violation is created.
- All violations are visible in the Violations page with status management.
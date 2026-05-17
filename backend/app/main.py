from contextlib import asynccontextmanager
from datetime import date, datetime

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select

from app.database import AsyncSessionLocal
from app.models.program import Program
from app.routers import broadcasts, ingest, programs, stats, violations
from app.services.scheduler import start_scheduler, stop_scheduler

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
        "contract_start": date(2024, 1, 1),
        "contract_end": date(2026, 12, 31),
        "notes": "James Cameron, 1997. TF1 broadcast rights only.",
    }
]


def run_migrations() -> None:
    import subprocess
    import sys
    from pathlib import Path

    ini_path = Path(__file__).resolve().parent.parent / "alembic.ini"
    subprocess.run(
        [sys.executable, "-m", "alembic", "-c", str(ini_path), "upgrade", "head"],
        check=True,
        cwd=str(ini_path.parent),
    )


async def seed_db() -> None:
    async with AsyncSessionLocal() as db:
        count = (await db.execute(select(Program))).scalars().first()
        if count is not None:
            return
        for data in SEED_PROGRAMS:
            program = Program(**data, created_at=datetime.utcnow(), updated_at=datetime.utcnow())
            db.add(program)
        await db.commit()


@asynccontextmanager
async def lifespan(app: FastAPI):
    run_migrations()
    await seed_db()
    start_scheduler()
    yield
    stop_scheduler()


app = FastAPI(title="TV Rights Monitor", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(programs.router, prefix="/api")
app.include_router(broadcasts.router, prefix="/api")
app.include_router(violations.router, prefix="/api")
app.include_router(ingest.router, prefix="/api")
app.include_router(stats.router, prefix="/api")


@app.get("/health")
async def health():
    return {"status": "ok"}

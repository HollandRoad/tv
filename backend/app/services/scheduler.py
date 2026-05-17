from apscheduler.schedulers.asyncio import AsyncIOScheduler

from app.config import settings
from app.database import AsyncSessionLocal
from app.services.ingest import run_ingestion

scheduler = AsyncIOScheduler()


async def ingest_epg_task() -> None:
    async with AsyncSessionLocal() as db:
        await run_ingestion(db, settings.countries_list, days=1)


def start_scheduler() -> None:
    scheduler.add_job(
        ingest_epg_task,
        trigger="cron",
        hour=settings.ingest_schedule_hour,
        minute=0,
        id="daily_epg_ingest",
        replace_existing=True,
    )
    scheduler.start()


def stop_scheduler() -> None:
    scheduler.shutdown(wait=False)

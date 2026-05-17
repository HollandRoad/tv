import asyncio
from dataclasses import dataclass
from datetime import date, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.broadcast import Broadcast
from app.models.program import Program
from app.services.adapters.base import EPGEntry
from app.services.adapters.justwatch import JustWatchAdapter
from app.services.compliance import check_broadcast
from app.services.epg import fetch_schedule
from app.services.matcher import find_best_match


@dataclass
class IngestResult:
    countries_fetched: int
    entries_fetched: int
    broadcasts_created: int
    broadcasts_skipped: int
    violations_created: int
    ran_at: datetime


_last_result: IngestResult | None = None
_last_platform_result: IngestResult | None = None


async def _process_entries(
    db: AsyncSession,
    entries: list[EPGEntry],
    programs: list[Program],
) -> tuple[int, int, int]:
    """
    Persist a list of EPGEntry objects as Broadcast rows, run compliance
    checks, and return (broadcasts_created, broadcasts_skipped, violations_created).
    """
    broadcasts_created = 0
    broadcasts_skipped = 0
    violations_created = 0

    for entry in entries:
        existing = await db.execute(
            select(Broadcast).where(
                Broadcast.raw_title == entry.raw_title,
                Broadcast.channel == entry.channel,
                Broadcast.air_date == entry.air_date,
            )
        )
        if existing.scalar_one_or_none() is not None:
            broadcasts_skipped += 1
            continue

        matched_program, score = find_best_match(entry.raw_title, programs)

        broadcast = Broadcast(
            raw_title=entry.raw_title,
            channel=entry.channel,
            platform_type=entry.platform_type,
            country=entry.country,
            air_date=entry.air_date,
            air_time=entry.air_time,
            source=entry.source,
            matched=matched_program is not None,
            match_score=score if matched_program else None,
            program_id=matched_program.id if matched_program else None,
            ingested_at=datetime.utcnow(),
        )
        db.add(broadcast)
        await db.flush()
        broadcasts_created += 1

        if matched_program:
            new_violations = await check_broadcast(broadcast, matched_program, db)
            for v in new_violations:
                db.add(v)
            violations_created += len(new_violations)

    return broadcasts_created, broadcasts_skipped, violations_created


async def run_ingestion(
    db: AsyncSession,
    countries: list[str],
    days: int = 1,
    target_date: date | None = None,
    queue: asyncio.Queue | None = None,
    progress_start: float = 0.0,
    progress_end: float = 1.0,
) -> IngestResult:
    """Fetch broadcast schedules from TVmaze and run compliance checks."""
    global _last_result

    end_date = target_date or date.today()
    dates = [end_date - timedelta(days=i) for i in range(days - 1, -1, -1)]

    result = await db.execute(select(Program))
    programs = result.scalars().all()

    total_combos = len(dates) * len(countries)
    span = progress_end - progress_start
    entries_fetched = 0
    broadcasts_created = 0
    broadcasts_skipped = 0
    violations_created = 0
    combo_idx = 0

    for fetch_date in dates:
        for country in countries:
            fetch_progress = progress_start + (combo_idx / total_combos) * span
            process_progress = progress_start + ((combo_idx + 0.5) / total_combos) * span
            combo_idx += 1

            if queue:
                await queue.put({
                    "type": "step", "source": "tvmaze",
                    "message": f"Fetching TVmaze: {country} — {fetch_date}",
                    "progress": fetch_progress,
                })

            entries = await fetch_schedule(country, fetch_date)
            entries_fetched += len(entries)

            if queue:
                await queue.put({
                    "type": "step", "source": "tvmaze",
                    "message": f"Processing {len(entries)} TVmaze entries for {country}…",
                    "progress": process_progress,
                })

            created, skipped, viol = await _process_entries(db, entries, programs)
            broadcasts_created += created
            broadcasts_skipped += skipped
            violations_created += viol

    await db.commit()

    if queue:
        await queue.put({
            "type": "phase_done", "source": "tvmaze",
            "message": (
                f"TVmaze done — {broadcasts_created} broadcast"
                f"{'s' if broadcasts_created != 1 else ''} created, "
                f"{violations_created} violation{'s' if violations_created != 1 else ''} detected"
            ),
            "broadcasts_created": broadcasts_created,
            "violations_created": violations_created,
            "progress": progress_end,
        })

    _last_result = IngestResult(
        countries_fetched=len(countries) * len(dates),
        entries_fetched=entries_fetched,
        broadcasts_created=broadcasts_created,
        broadcasts_skipped=broadcasts_skipped,
        violations_created=violations_created,
        ran_at=datetime.utcnow(),
    )
    return _last_result


async def run_platform_ingestion(
    db: AsyncSession,
    adapter: JustWatchAdapter,
    queue: asyncio.Queue | None = None,
    progress_start: float = 0.0,
    progress_end: float = 1.0,
) -> IngestResult:
    """
    Fetch ALL titles available on the configured streaming platforms and run compliance checks.

    Browses the full provider catalog (not just catalog titles) so every show on the
    platform appears in the Broadcasts list, matched or not.
    """
    global _last_platform_result

    result = await db.execute(select(Program))
    programs = result.scalars().all()

    today = date.today()

    if queue:
        n = len(adapter.countries)
        await queue.put({
            "type": "step", "source": "justwatch",
            "message": f"Starting JustWatch browse — {n} countr{'y' if n == 1 else 'ies'}",
            "progress": progress_start,
        })

    fetch_end = progress_start + (progress_end - progress_start) * 0.85
    entries = await adapter.fetch_all_entries(
        today, queue=queue, progress_start=progress_start, progress_end=fetch_end
    )

    if queue:
        await queue.put({
            "type": "step", "source": "justwatch",
            "message": f"Processing {len(entries)} JustWatch entries…",
            "progress": fetch_end,
        })

    created, skipped, violations_created = await _process_entries(db, entries, programs)

    await db.commit()

    if queue:
        await queue.put({
            "type": "phase_done", "source": "justwatch",
            "message": (
                f"JustWatch done — {created} broadcast"
                f"{'s' if created != 1 else ''} created, "
                f"{violations_created} violation{'s' if violations_created != 1 else ''} detected"
            ),
            "broadcasts_created": created,
            "violations_created": violations_created,
            "progress": progress_end,
        })

    _last_platform_result = IngestResult(
        countries_fetched=len(adapter.countries),
        entries_fetched=len(entries),
        broadcasts_created=created,
        broadcasts_skipped=skipped,
        violations_created=violations_created,
        ran_at=datetime.utcnow(),
    )
    return _last_platform_result


def get_last_result() -> IngestResult | None:
    return _last_result


def get_last_platform_result() -> IngestResult | None:
    return _last_platform_result

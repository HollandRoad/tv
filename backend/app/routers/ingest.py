import asyncio
import json

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import get_db
from app.services.adapters.justwatch import COUNTRY_TO_LOCALE, JustWatchAdapter, PROVIDER_NAMES
from app.services.ingest import (
    get_last_platform_result,
    get_last_result,
    run_ingestion,
    run_platform_ingestion,
)

router = APIRouter(prefix="/ingest", tags=["ingest"])


class ScreenRequest(BaseModel):
    sources: list[str] = Field(default=["tvmaze", "justwatch"])
    countries: list[str] = Field(default=["FR"])
    days: int = Field(default=1, ge=1, le=30)
    providers: list[str] = Field(default=["nfx", "prv", "dnp"])


_COUNTRY_META: dict[str, tuple[str, str, str]] = {
    "FR": ("France", "🇫🇷", "Western Europe"),
    "GB": ("United Kingdom", "🇬🇧", "Western Europe"),
    "DE": ("Germany", "🇩🇪", "Western Europe"),
    "ES": ("Spain", "🇪🇸", "Western Europe"),
    "IT": ("Italy", "🇮🇹", "Western Europe"),
    "NL": ("Netherlands", "🇳🇱", "Western Europe"),
    "BE": ("Belgium", "🇧🇪", "Western Europe"),
    "CH": ("Switzerland", "🇨🇭", "Western Europe"),
    "PT": ("Portugal", "🇵🇹", "Western Europe"),
    "AT": ("Austria", "🇦🇹", "Western Europe"),
    "IE": ("Ireland", "🇮🇪", "Western Europe"),
    "LU": ("Luxembourg", "🇱🇺", "Western Europe"),
    "SE": ("Sweden", "🇸🇪", "Northern Europe"),
    "NO": ("Norway", "🇳🇴", "Northern Europe"),
    "DK": ("Denmark", "🇩🇰", "Northern Europe"),
    "FI": ("Finland", "🇫🇮", "Northern Europe"),
    "PL": ("Poland", "🇵🇱", "Eastern Europe"),
    "CZ": ("Czech Republic", "🇨🇿", "Eastern Europe"),
    "HU": ("Hungary", "🇭🇺", "Eastern Europe"),
    "RO": ("Romania", "🇷🇴", "Eastern Europe"),
    "GR": ("Greece", "🇬🇷", "Eastern Europe"),
    "SK": ("Slovakia", "🇸🇰", "Eastern Europe"),
    "HR": ("Croatia", "🇭🇷", "Eastern Europe"),
    "RS": ("Serbia", "🇷🇸", "Eastern Europe"),
    "BG": ("Bulgaria", "🇧🇬", "Eastern Europe"),
    "US": ("United States", "🇺🇸", "North America"),
    "CA": ("Canada", "🇨🇦", "North America"),
    "BR": ("Brazil", "🇧🇷", "Latin America"),
    "MX": ("Mexico", "🇲🇽", "Latin America"),
    "AR": ("Argentina", "🇦🇷", "Latin America"),
    "CO": ("Colombia", "🇨🇴", "Latin America"),
    "CL": ("Chile", "🇨🇱", "Latin America"),
    "AU": ("Australia", "🇦🇺", "Asia-Pacific"),
    "NZ": ("New Zealand", "🇳🇿", "Asia-Pacific"),
    "JP": ("Japan", "🇯🇵", "Asia-Pacific"),
    "KR": ("South Korea", "🇰🇷", "Asia-Pacific"),
    "IN": ("India", "🇮🇳", "Asia-Pacific"),
    "SG": ("Singapore", "🇸🇬", "Asia-Pacific"),
    "ID": ("Indonesia", "🇮🇩", "Asia-Pacific"),
    "TH": ("Thailand", "🇹🇭", "Asia-Pacific"),
    "MY": ("Malaysia", "🇲🇾", "Asia-Pacific"),
    "PH": ("Philippines", "🇵🇭", "Asia-Pacific"),
    "TR": ("Turkey", "🇹🇷", "Middle East & Africa"),
    "ZA": ("South Africa", "🇿🇦", "Middle East & Africa"),
    "IL": ("Israel", "🇮🇱", "Middle East & Africa"),
}


@router.post("/run")
async def trigger_ingestion(days: int = 1, db: AsyncSession = Depends(get_db)):
    """Fetch broadcast schedules from TVmaze and run compliance checks."""
    result = await run_ingestion(db, settings.countries_list, days=days)
    return {
        "countries_fetched": result.countries_fetched,
        "entries_fetched": result.entries_fetched,
        "broadcasts_created": result.broadcasts_created,
        "broadcasts_skipped": result.broadcasts_skipped,
        "violations_created": result.violations_created,
        "ran_at": result.ran_at.isoformat(),
    }


@router.post("/platforms")
async def trigger_platform_ingestion(
    providers: str | None = None,
    countries: str | None = None,
    db: AsyncSession = Depends(get_db),
):
    """
    Check streaming platform availability via JustWatch.

    Searches for every program in the catalog on the configured platforms
    and flags any contract violations found (unauthorized platform, country, etc.).

    Query params:
      - providers: comma-separated JustWatch provider IDs (default from settings).
                   e.g. "nfx,prv,dnp"  →  Netflix, Amazon Prime Video, Disney+
      - countries: comma-separated ISO country codes (default from settings).
    """
    providers_str = providers or settings.justwatch_providers
    countries_str = countries or settings.justwatch_countries

    adapter = JustWatchAdapter.from_config(providers_str, countries_str)
    result = await run_platform_ingestion(db, adapter)
    return {
        "providers_checked": adapter.providers,
        "countries_checked": adapter.countries,
        "entries_fetched": result.entries_fetched,
        "broadcasts_created": result.broadcasts_created,
        "broadcasts_skipped": result.broadcasts_skipped,
        "violations_created": result.violations_created,
        "ran_at": result.ran_at.isoformat(),
    }


@router.get("/status")
async def ingest_status():
    """Last ingestion timestamps and counts for both EPG and platform adapters."""
    last = get_last_result()
    last_platform = get_last_platform_result()
    return {
        "epg": (
            {
                "status": "ok",
                "ran_at": last.ran_at.isoformat(),
                "broadcasts_created": last.broadcasts_created,
                "violations_created": last.violations_created,
            }
            if last
            else {"status": "never_run"}
        ),
        "platforms": (
            {
                "status": "ok",
                "ran_at": last_platform.ran_at.isoformat(),
                "broadcasts_created": last_platform.broadcasts_created,
                "violations_created": last_platform.violations_created,
            }
            if last_platform
            else {"status": "never_run"}
        ),
    }


@router.get("/providers")
async def list_providers():
    """List all supported JustWatch streaming platform provider IDs and their names."""
    return {
        "providers": [
            {"id": pid, "name": name} for pid, name in PROVIDER_NAMES.items()
        ]
    }


@router.get("/available-countries")
async def list_available_countries():
    """Return all countries available per source, grouped by region."""
    justwatch_codes = set(COUNTRY_TO_LOCALE.keys())
    by_region: dict[str, list[dict]] = {}
    for code, (name, flag, region) in _COUNTRY_META.items():
        entry = {
            "code": code,
            "name": name,
            "flag": flag,
            "sources": {"tvmaze": True, "justwatch": code in justwatch_codes},
        }
        by_region.setdefault(region, []).append(entry)
    for region in by_region:
        by_region[region].sort(key=lambda c: c["name"])
    return {
        "regions": [
            {"name": region, "countries": countries}
            for region, countries in sorted(by_region.items())
        ]
    }


@router.get("/screen-stream")
async def screen_broadcasts_stream(
    sources: str = "tvmaze",
    countries: str = "FR",
    providers: str = "nfx,prv,dnp",
    days: int = 1,
    db: AsyncSession = Depends(get_db),
):
    """
    SSE endpoint: stream real-time progress events while running a screening.
    Each event is a JSON object on a `data:` line. Final event has type "done" or "error".
    """
    sources_list = [s.strip() for s in sources.split(",") if s.strip()]
    countries_list = [c.strip() for c in countries.split(",") if c.strip()]
    providers_list = [p.strip() for p in providers.split(",") if p.strip()]

    has_tvmaze = "tvmaze" in sources_list
    has_jw = "justwatch" in sources_list
    tvmaze_end = 0.4 if (has_tvmaze and has_jw) else (1.0 if has_tvmaze else 0.0)
    jw_start = tvmaze_end

    main_queue: asyncio.Queue = asyncio.Queue()

    async def run() -> None:
        try:
            await main_queue.put({
                "type": "start",
                "sources": sources_list,
                "countries": countries_list,
                "progress": 0.0,
            })
            tvmaze_result = None
            jw_result = None

            if has_tvmaze:
                tvmaze_result = await run_ingestion(
                    db, countries_list, days=days,
                    queue=main_queue, progress_start=0.0, progress_end=tvmaze_end,
                )

            if has_jw:
                adapter = JustWatchAdapter(providers=providers_list, countries=countries_list)
                jw_result = await run_platform_ingestion(
                    db, adapter,
                    queue=main_queue, progress_start=jw_start, progress_end=0.95,
                )

            total_created = (
                (tvmaze_result.broadcasts_created if tvmaze_result else 0)
                + (jw_result.broadcasts_created if jw_result else 0)
            )
            total_violations = (
                (tvmaze_result.violations_created if tvmaze_result else 0)
                + (jw_result.violations_created if jw_result else 0)
            )
            await main_queue.put({
                "type": "done",
                "progress": 1.0,
                "broadcasts_created": total_created,
                "violations_created": total_violations,
            })
        except Exception as exc:
            await main_queue.put({"type": "error", "message": str(exc), "progress": 0.0})

    asyncio.create_task(run())

    async def generate():
        while True:
            event = await main_queue.get()
            yield f"data: {json.dumps(event)}\n\n"
            if event.get("type") in ("done", "error"):
                break

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.post("/screen")
async def screen_broadcasts(body: ScreenRequest, db: AsyncSession = Depends(get_db)):
    """
    Unified screening endpoint: run TVmaze EPG and/or JustWatch platform ingestion
    in one request with explicit source, country, and provider selection.
    """
    result: dict = {"sources_run": [], "countries": body.countries}

    if "tvmaze" in body.sources:
        r = await run_ingestion(db, body.countries, days=body.days)
        result["tvmaze"] = {
            "countries_fetched": r.countries_fetched,
            "entries_fetched": r.entries_fetched,
            "broadcasts_created": r.broadcasts_created,
            "broadcasts_skipped": r.broadcasts_skipped,
            "violations_created": r.violations_created,
            "ran_at": r.ran_at.isoformat(),
        }
        result["sources_run"].append("tvmaze")

    if "justwatch" in body.sources:
        adapter = JustWatchAdapter(providers=body.providers, countries=body.countries)
        r = await run_platform_ingestion(db, adapter)
        result["justwatch"] = {
            "providers_checked": adapter.providers,
            "countries_checked": adapter.countries,
            "entries_fetched": r.entries_fetched,
            "broadcasts_created": r.broadcasts_created,
            "broadcasts_skipped": r.broadcasts_skipped,
            "violations_created": r.violations_created,
            "ran_at": r.ran_at.isoformat(),
        }
        result["sources_run"].append("justwatch")

    return result

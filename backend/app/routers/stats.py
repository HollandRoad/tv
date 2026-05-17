from datetime import datetime, timedelta

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.broadcast import Broadcast
from app.models.program import Program
from app.models.violation import Violation

router = APIRouter(prefix="/stats", tags=["stats"])


@router.get("")
async def get_stats(db: AsyncSession = Depends(get_db)):
    total_programs = (await db.execute(select(func.count()).select_from(Program))).scalar_one()

    seven_days_ago = datetime.utcnow() - timedelta(days=7)
    broadcasts_7d = (
        await db.execute(
            select(func.count()).select_from(Broadcast).where(Broadcast.air_date >= seven_days_ago.date())
        )
    ).scalar_one()

    open_violations = (
        await db.execute(select(func.count()).select_from(Violation).where(Violation.status == "open"))
    ).scalar_one()

    # Programs with at least one open violation
    programs_at_risk = (
        await db.execute(
            select(func.count(func.distinct(Violation.program_id))).where(Violation.status == "open")
        )
    ).scalar_one()

    # Violations by type
    vtype_rows = await db.execute(
        select(Violation.violation_type, func.count()).group_by(Violation.violation_type)
    )
    violations_by_type = {row[0]: row[1] for row in vtype_rows}

    return {
        "total_programs": total_programs,
        "broadcasts_7d": broadcasts_7d,
        "open_violations": open_violations,
        "programs_at_risk": programs_at_risk,
        "violations_by_type": violations_by_type,
    }

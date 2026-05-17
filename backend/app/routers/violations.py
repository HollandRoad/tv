from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.violation import Violation
from app.schemas.violation import ViolationOut, ViolationPatch

router = APIRouter(prefix="/violations", tags=["violations"])


@router.get("", response_model=list[ViolationOut])
async def list_violations(
    program_id: int | None = None,
    status: str | None = None,
    violation_type: str | None = None,
    db: AsyncSession = Depends(get_db),
):
    query = select(Violation).order_by(Violation.detected_at.desc())
    if program_id is not None:
        query = query.where(Violation.program_id == program_id)
    if status is not None:
        query = query.where(Violation.status == status)
    if violation_type is not None:
        query = query.where(Violation.violation_type == violation_type)
    result = await db.execute(query)
    return result.scalars().all()


@router.get("/{violation_id}", response_model=ViolationOut)
async def get_violation(violation_id: int, db: AsyncSession = Depends(get_db)):
    violation = await db.get(Violation, violation_id)
    if not violation:
        raise HTTPException(status_code=404, detail="Violation not found")
    return violation


@router.patch("/{violation_id}", response_model=ViolationOut)
async def patch_violation(violation_id: int, data: ViolationPatch, db: AsyncSession = Depends(get_db)):
    violation = await db.get(Violation, violation_id)
    if not violation:
        raise HTTPException(status_code=404, detail="Violation not found")
    if data.status not in ("open", "acknowledged", "resolved"):
        raise HTTPException(status_code=400, detail="Invalid status")
    violation.status = data.status
    if data.notes is not None:
        violation.notes = data.notes
    await db.commit()
    await db.refresh(violation)
    return violation

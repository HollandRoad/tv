from datetime import date, datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.broadcast import Broadcast
from app.schemas.broadcast import BroadcastCreate, BroadcastOut

router = APIRouter(prefix="/broadcasts", tags=["broadcasts"])


@router.get("", response_model=list[BroadcastOut])
async def list_broadcasts(
    program_id: int | None = None,
    matched: bool | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    source: str | None = None,
    country: str | None = None,
    platform_type: str | None = None,
    channel: str | None = None,
    title: str | None = None,
    db: AsyncSession = Depends(get_db),
):
    query = select(Broadcast).order_by(Broadcast.ingested_at.desc(), Broadcast.air_date.desc())
    if program_id is not None:
        query = query.where(Broadcast.program_id == program_id)
    if title is not None:
        query = query.where(Broadcast.raw_title.ilike(f"%{title}%"))
    if matched is not None:
        query = query.where(Broadcast.matched == matched)
    if date_from is not None:
        query = query.where(Broadcast.air_date >= date_from)
    if date_to is not None:
        query = query.where(Broadcast.air_date <= date_to)
    if source is not None:
        query = query.where(Broadcast.source == source)
    if country is not None:
        query = query.where(Broadcast.country == country)
    if platform_type is not None:
        query = query.where(Broadcast.platform_type == platform_type)
    if channel is not None:
        query = query.where(Broadcast.channel.ilike(f"%{channel}%"))
    result = await db.execute(query)
    return result.scalars().all()


@router.get("/{broadcast_id}", response_model=BroadcastOut)
async def get_broadcast(broadcast_id: int, db: AsyncSession = Depends(get_db)):
    broadcast = await db.get(Broadcast, broadcast_id)
    if not broadcast:
        raise HTTPException(status_code=404, detail="Broadcast not found")
    return broadcast


@router.post("", response_model=BroadcastOut, status_code=201)
async def create_broadcast(data: BroadcastCreate, db: AsyncSession = Depends(get_db)):
    broadcast = Broadcast(
        **data.model_dump(),
        matched=data.program_id is not None,
        ingested_at=datetime.utcnow(),
    )
    db.add(broadcast)
    await db.commit()
    await db.refresh(broadcast)
    return broadcast

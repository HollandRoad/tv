from datetime import date, datetime, time

from pydantic import BaseModel


class BroadcastBase(BaseModel):
    raw_title: str
    channel: str
    platform_type: str = "tv"
    country: str
    air_date: date
    air_time: time | None = None
    source: str = "manual"


class BroadcastCreate(BroadcastBase):
    program_id: int | None = None


class BroadcastOut(BroadcastBase):
    id: int
    program_id: int | None
    matched: bool
    match_score: float | None
    ingested_at: datetime

    model_config = {"from_attributes": True}

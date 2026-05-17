from datetime import datetime

from pydantic import BaseModel


class ViolationOut(BaseModel):
    id: int
    program_id: int
    broadcast_id: int
    violation_type: str
    description: str
    detected_at: datetime
    status: str
    notes: str | None

    model_config = {"from_attributes": True}


class ViolationPatch(BaseModel):
    status: str
    notes: str | None = None

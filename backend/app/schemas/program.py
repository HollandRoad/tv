from datetime import date, datetime

from pydantic import BaseModel


class ProgramBase(BaseModel):
    title: str
    type: str
    allowed_channels: list[str] = []
    allowed_svod: bool = False
    allowed_avod: bool = False
    allowed_fvod: bool = False
    allowed_countries: list[str] = []
    max_diffusions: int | None = None
    contract_start: date | None = None
    contract_end: date | None = None
    notes: str | None = None


class ProgramCreate(ProgramBase):
    pass


class ProgramUpdate(ProgramBase):
    pass


class ProgramOut(ProgramBase):
    id: int
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}

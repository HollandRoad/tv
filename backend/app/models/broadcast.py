from datetime import date, datetime, time

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Broadcast(Base):
    __tablename__ = "broadcasts"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    program_id: Mapped[int | None] = mapped_column(sa.Integer, sa.ForeignKey("programs.id"), nullable=True)
    raw_title: Mapped[str] = mapped_column(sa.String, nullable=False)
    channel: Mapped[str] = mapped_column(sa.String, nullable=False)
    platform_type: Mapped[str] = mapped_column(sa.String, nullable=False, default="tv")
    country: Mapped[str] = mapped_column(sa.String(10), nullable=False)
    air_date: Mapped[date] = mapped_column(sa.Date, nullable=False)
    air_time: Mapped[time | None] = mapped_column(sa.Time, nullable=True)
    source: Mapped[str] = mapped_column(sa.String, nullable=False, default="tvmaze")
    matched: Mapped[bool] = mapped_column(sa.Boolean, default=False)
    match_score: Mapped[float | None] = mapped_column(sa.Float, nullable=True)
    ingested_at: Mapped[datetime] = mapped_column(sa.DateTime, default=datetime.utcnow)

    program: Mapped["Program | None"] = relationship(back_populates="broadcasts")
    violations: Mapped[list["Violation"]] = relationship(back_populates="broadcast", lazy="select")

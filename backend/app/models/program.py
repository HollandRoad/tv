from datetime import date, datetime

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Program(Base):
    __tablename__ = "programs"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(sa.String, nullable=False)
    type: Mapped[str] = mapped_column(sa.String, nullable=False)  # movie | series | documentary
    created_at: Mapped[datetime] = mapped_column(sa.DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(sa.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    allowed_channels: Mapped[list] = mapped_column(sa.JSON, default=list)
    allowed_svod: Mapped[bool] = mapped_column(sa.Boolean, default=False)
    allowed_avod: Mapped[bool] = mapped_column(sa.Boolean, default=False)
    allowed_fvod: Mapped[bool] = mapped_column(sa.Boolean, default=False)
    allowed_countries: Mapped[list] = mapped_column(sa.JSON, default=list)
    max_diffusions: Mapped[int | None] = mapped_column(sa.Integer, nullable=True)
    contract_start: Mapped[date | None] = mapped_column(sa.Date, nullable=True)
    contract_end: Mapped[date | None] = mapped_column(sa.Date, nullable=True)
    notes: Mapped[str | None] = mapped_column(sa.Text, nullable=True)

    broadcasts: Mapped[list["Broadcast"]] = relationship(back_populates="program", lazy="select")
    violations: Mapped[list["Violation"]] = relationship(back_populates="program", lazy="select")

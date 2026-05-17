from datetime import datetime

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Violation(Base):
    __tablename__ = "violations"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    program_id: Mapped[int] = mapped_column(sa.Integer, sa.ForeignKey("programs.id"), nullable=False)
    broadcast_id: Mapped[int] = mapped_column(sa.Integer, sa.ForeignKey("broadcasts.id"), nullable=False)
    violation_type: Mapped[str] = mapped_column(sa.String, nullable=False)
    description: Mapped[str] = mapped_column(sa.Text, nullable=False)
    detected_at: Mapped[datetime] = mapped_column(sa.DateTime, default=datetime.utcnow)
    status: Mapped[str] = mapped_column(sa.String, nullable=False, default="open")
    notes: Mapped[str | None] = mapped_column(sa.Text, nullable=True)

    program: Mapped["Program"] = relationship(back_populates="violations")
    broadcast: Mapped["Broadcast"] = relationship(back_populates="violations")

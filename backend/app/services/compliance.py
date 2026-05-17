from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.broadcast import Broadcast
from app.models.program import Program
from app.models.violation import Violation


async def check_broadcast(broadcast: Broadcast, program: Program, db: AsyncSession) -> list[Violation]:
    violations = []

    def make_violation(vtype: str, description: str) -> Violation:
        return Violation(
            program_id=program.id,
            broadcast_id=broadcast.id,
            violation_type=vtype,
            description=description,
            detected_at=datetime.utcnow(),
            status="open",
        )

    # 1. Channel check (tv only)
    if broadcast.platform_type == "tv":
        if program.allowed_channels and broadcast.channel not in program.allowed_channels:
            violations.append(
                make_violation(
                    "unauthorized_channel",
                    f"'{broadcast.channel}' is not in allowed channels {program.allowed_channels}",
                )
            )

    # 2. Platform type check
    if broadcast.platform_type == "svod" and not program.allowed_svod:
        violations.append(make_violation("unauthorized_platform_type", "SVOD broadcast not authorized"))
    if broadcast.platform_type == "avod" and not program.allowed_avod:
        violations.append(make_violation("unauthorized_platform_type", "AVOD broadcast not authorized"))
    if broadcast.platform_type == "fvod" and not program.allowed_fvod:
        violations.append(make_violation("unauthorized_platform_type", "FVOD broadcast not authorized"))

    # 3. Diffusion count check
    if program.max_diffusions is not None:
        result = await db.execute(
            select(func.count()).where(
                Broadcast.program_id == program.id,
                Broadcast.matched == True,  # noqa: E712
            )
        )
        count = result.scalar_one()
        if count > program.max_diffusions:
            violations.append(
                make_violation(
                    "max_diffusions_exceeded",
                    f"Broadcast #{count} exceeds max allowed diffusions ({program.max_diffusions})",
                )
            )

    # 4. Contract window check
    air_date = broadcast.air_date
    if program.contract_start and air_date < program.contract_start:
        violations.append(
            make_violation(
                "outside_contract_window",
                f"Broadcast on {air_date} is before contract start ({program.contract_start})",
            )
        )
    if program.contract_end and air_date > program.contract_end:
        violations.append(
            make_violation(
                "outside_contract_window",
                f"Broadcast on {air_date} is after contract end ({program.contract_end})",
            )
        )

    # 5. Country check
    if program.allowed_countries and broadcast.country not in program.allowed_countries:
        violations.append(
            make_violation(
                "unauthorized_country",
                f"'{broadcast.country}' is not in allowed countries {program.allowed_countries}",
            )
        )

    return violations

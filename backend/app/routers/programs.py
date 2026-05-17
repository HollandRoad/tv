from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.program import Program
from app.schemas.program import ProgramCreate, ProgramOut, ProgramUpdate

router = APIRouter(prefix="/programs", tags=["programs"])


@router.get("", response_model=list[ProgramOut])
async def list_programs(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Program).order_by(Program.title))
    return result.scalars().all()


@router.get("/{program_id}", response_model=ProgramOut)
async def get_program(program_id: int, db: AsyncSession = Depends(get_db)):
    program = await db.get(Program, program_id)
    if not program:
        raise HTTPException(status_code=404, detail="Program not found")
    return program


@router.post("", response_model=ProgramOut, status_code=201)
async def create_program(data: ProgramCreate, db: AsyncSession = Depends(get_db)):
    program = Program(**data.model_dump(), created_at=datetime.utcnow(), updated_at=datetime.utcnow())
    db.add(program)
    await db.commit()
    await db.refresh(program)
    return program


@router.put("/{program_id}", response_model=ProgramOut)
async def update_program(program_id: int, data: ProgramUpdate, db: AsyncSession = Depends(get_db)):
    program = await db.get(Program, program_id)
    if not program:
        raise HTTPException(status_code=404, detail="Program not found")
    for field, value in data.model_dump().items():
        setattr(program, field, value)
    program.updated_at = datetime.utcnow()
    await db.commit()
    await db.refresh(program)
    return program


@router.delete("/{program_id}", status_code=204)
async def delete_program(program_id: int, db: AsyncSession = Depends(get_db)):
    program = await db.get(Program, program_id)
    if not program:
        raise HTTPException(status_code=404, detail="Program not found")
    await db.delete(program)
    await db.commit()

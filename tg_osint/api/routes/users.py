"""User / member endpoints."""

from __future__ import annotations

from typing import Annotated, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from tg_osint.api.schemas import UserResponse
from tg_osint.database import get_db
from tg_osint.models import User

router = APIRouter(prefix="/users", tags=["users"])
DB = Annotated[AsyncSession, Depends(get_db)]


@router.get("/", response_model=list[UserResponse])
async def list_users(
    db: DB,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=500),
    is_scam: Optional[bool] = Query(None),
    min_risk: Optional[float] = Query(None, ge=0.0, le=10.0),
):
    query = select(User).offset(skip).limit(limit)
    if is_scam is not None:
        query = query.where(User.is_scam == is_scam)
    if min_risk is not None:
        query = query.where(User.risk_score >= min_risk)
    result = await db.execute(query)
    return result.scalars().all()


@router.get("/{user_id}", response_model=UserResponse)
async def get_user(user_id: int, db: DB):
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user

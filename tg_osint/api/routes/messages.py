"""Message retrieval and search endpoints."""

from __future__ import annotations

from typing import Annotated, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from tg_osint.api.schemas import MessageResponse, SearchResponse
from tg_osint.database import get_db
from tg_osint.models import Message

router = APIRouter(prefix="/messages", tags=["messages"])
DB = Annotated[AsyncSession, Depends(get_db)]


@router.get("/", response_model=list[MessageResponse])
async def list_messages(
    db: DB,
    channel_id: Optional[int] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=500),
):
    query = select(Message).order_by(Message.message_date.desc()).offset(skip).limit(limit)
    if channel_id is not None:
        query = query.where(Message.channel_id == channel_id)
    result = await db.execute(query)
    return result.scalars().all()


@router.get("/search", response_model=SearchResponse)
async def search_messages(
    db: DB,
    q: str = Query(..., min_length=2, description="Search query"),
    channel_ids: Optional[str] = Query(None, description="Comma-separated channel IDs"),
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
):
    query = select(Message).where(Message.text.ilike(f"%{q}%"))

    if channel_ids:
        ids = [int(i.strip()) for i in channel_ids.split(",") if i.strip().isdigit()]
        if ids:
            query = query.where(Message.channel_id.in_(ids))

    total_query = select(func.count()).select_from(query.subquery())
    total = await db.scalar(total_query) or 0

    query = query.order_by(Message.message_date.desc()).offset(offset).limit(limit)
    result = await db.execute(query)
    messages = result.scalars().all()

    return SearchResponse(total=total, results=messages)


@router.get("/{message_id}", response_model=MessageResponse)
async def get_message(message_id: int, db: DB):
    from fastapi import HTTPException

    result = await db.execute(select(Message).where(Message.id == message_id))
    msg = result.scalar_one_or_none()
    if not msg:
        raise HTTPException(status_code=404, detail="Message not found")
    return msg

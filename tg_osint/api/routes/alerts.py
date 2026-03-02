"""Alert management endpoints."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from tg_osint.api.schemas import AlertCreate, AlertResponse
from tg_osint.database import get_db
from tg_osint.models import Alert, Channel

router = APIRouter(prefix="/alerts", tags=["alerts"])
DB = Annotated[AsyncSession, Depends(get_db)]


@router.get("/", response_model=list[AlertResponse])
async def list_alerts(db: DB, skip: int = Query(0, ge=0), limit: int = Query(50, ge=1, le=200)):
    result = await db.execute(select(Alert).offset(skip).limit(limit))
    return result.scalars().all()


@router.post("/", response_model=AlertResponse, status_code=201)
async def create_alert(body: AlertCreate, db: DB):
    result = await db.execute(select(Channel).where(Channel.id == body.channel_id))
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Channel not found")

    alert = Alert(
        channel_id=body.channel_id,
        name=body.name,
        keywords=body.keywords,
        regex_pattern=body.regex_pattern,
        notify_webhook=body.notify_webhook,
    )
    db.add(alert)
    await db.commit()
    await db.refresh(alert)
    return alert


@router.delete("/{alert_id}", status_code=204)
async def delete_alert(alert_id: int, db: DB):
    result = await db.execute(select(Alert).where(Alert.id == alert_id))
    alert = result.scalar_one_or_none()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    await db.delete(alert)
    await db.commit()


@router.patch("/{alert_id}/toggle", response_model=AlertResponse)
async def toggle_alert(alert_id: int, db: DB):
    result = await db.execute(select(Alert).where(Alert.id == alert_id))
    alert = result.scalar_one_or_none()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    alert.is_active = not alert.is_active
    await db.commit()
    await db.refresh(alert)
    return alert

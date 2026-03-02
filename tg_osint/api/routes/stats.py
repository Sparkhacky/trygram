"""Dashboard statistics endpoint."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from tg_osint.api.schemas import DashboardStats, ScrapeJobResponse
from tg_osint.database import get_db
from tg_osint.models import Channel, IOC, Message, ScrapeJob, ScrapeStatus, User

router = APIRouter(prefix="/stats", tags=["stats"])
DB = Annotated[AsyncSession, Depends(get_db)]


@router.get("/", response_model=DashboardStats)
async def dashboard_stats(db: DB):
    total_channels = await db.scalar(select(func.count(Channel.id))) or 0
    active_channels = await db.scalar(
        select(func.count(Channel.id)).where(Channel.scrape_status == ScrapeStatus.active)
    ) or 0
    total_messages = await db.scalar(select(func.count(Message.id))) or 0
    total_users = await db.scalar(select(func.count(User.id))) or 0
    total_iocs = await db.scalar(select(func.count(IOC.id))) or 0
    malicious_iocs = await db.scalar(
        select(func.count(IOC.id)).where(IOC.is_malicious == True)  # noqa: E712
    ) or 0

    jobs_result = await db.execute(
        select(ScrapeJob).order_by(ScrapeJob.started_at.desc()).limit(5)
    )
    recent_jobs = jobs_result.scalars().all()

    return DashboardStats(
        total_channels=total_channels,
        active_channels=active_channels,
        total_messages=total_messages,
        total_users=total_users,
        total_iocs=total_iocs,
        malicious_iocs=malicious_iocs,
        recent_jobs=recent_jobs,
    )

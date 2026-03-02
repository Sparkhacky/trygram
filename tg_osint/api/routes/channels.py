"""Channel management endpoints."""

from __future__ import annotations

import asyncio
import logging
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from tg_osint.api.schemas import ChannelCreate, ChannelResponse, ChannelStats, ScrapeJobResponse
from tg_osint.database import get_db
from tg_osint.models import Channel, Message, IOC, ScrapeJob, ScrapeStatus, User, ChannelMember
from tg_osint.scraper import TelegramScraper
from tg_osint import storage

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/channels", tags=["channels"])

DB = Annotated[AsyncSession, Depends(get_db)]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _scraper() -> TelegramScraper:
    return TelegramScraper()


async def _run_channel_scrape(channel_id: int) -> None:
    """Background task: scrape messages + members for a channel."""
    from tg_osint.database import AsyncSessionLocal

    async with AsyncSessionLocal() as session:
        result = await session.execute(select(Channel).where(Channel.id == channel_id))
        channel = result.scalar_one_or_none()
        if not channel:
            return

        job = await storage.start_scrape_job(session, channel_id)
        await storage.set_channel_status(session, channel_id, ScrapeStatus.active)
        await session.commit()

        msgs_count = 0
        iocs_count = 0
        members_count = 0
        error = None

        try:
            identifier = channel.username or channel.telegram_id
            async with TelegramScraper() as scraper:
                # Refresh channel metadata
                info = await scraper.get_channel_info(identifier)
                if info:
                    for k, v in info.items():
                        if hasattr(Channel, k) and v is not None:
                            setattr(channel, k, v)

                # Scrape messages (last 500 per run)
                async for msg_data in scraper.iter_messages(identifier, limit=500):
                    msg = await storage.upsert_message(session, channel, msg_data)
                    if msg:
                        msgs_count += 1
                        iocs_count += len(msg_data.get("iocs", []))
                    if msgs_count % 50 == 0:
                        await session.commit()

                # Scrape members (groups only)
                if channel.channel_type in ("group", "supergroup"):
                    async for user_data in scraper.iter_members(identifier):
                        user = await storage.upsert_user(session, user_data)
                        await storage.upsert_channel_member(session, channel, user)
                        members_count += 1

            from datetime import datetime
            channel.last_scraped_at = datetime.utcnow()
            await storage.set_channel_status(session, channel_id, ScrapeStatus.active)

        except Exception as exc:
            error = str(exc)
            logger.error("Scrape failed for channel %d: %s", channel_id, exc)
            await storage.set_channel_status(session, channel_id, ScrapeStatus.error)

        finally:
            await storage.finish_scrape_job(
                session,
                job,
                messages_scraped=msgs_count,
                members_scraped=members_count,
                iocs_found=iocs_count,
                error=error,
            )
            await session.commit()


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@router.get("/", response_model=list[ChannelResponse])
async def list_channels(
    db: DB,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
):
    result = await db.execute(select(Channel).offset(skip).limit(limit))
    return result.scalars().all()


@router.post("/", response_model=ChannelResponse, status_code=201)
async def add_channel(
    body: ChannelCreate,
    background_tasks: BackgroundTasks,
    db: DB,
):
    """Add a new channel to monitor. Immediately kicks off a background scrape."""
    identifier = body.identifier.lstrip("@")
    if identifier.startswith("t.me/"):
        identifier = identifier.split("t.me/")[-1]

    async with TelegramScraper() as scraper:
        info = await scraper.get_channel_info(identifier)

    if not info:
        raise HTTPException(status_code=404, detail="Channel not found or private")

    info["scrape_interval_minutes"] = body.scrape_interval_minutes
    channel = await storage.upsert_channel(db, info)
    await db.commit()
    await db.refresh(channel)

    background_tasks.add_task(_run_channel_scrape, channel.id)
    return channel


@router.get("/{channel_id}", response_model=ChannelResponse)
async def get_channel(channel_id: int, db: DB):
    result = await db.execute(select(Channel).where(Channel.id == channel_id))
    channel = result.scalar_one_or_none()
    if not channel:
        raise HTTPException(status_code=404, detail="Channel not found")
    return channel


@router.delete("/{channel_id}", status_code=204)
async def delete_channel(channel_id: int, db: DB):
    result = await db.execute(select(Channel).where(Channel.id == channel_id))
    channel = result.scalar_one_or_none()
    if not channel:
        raise HTTPException(status_code=404, detail="Channel not found")
    await db.delete(channel)
    await db.commit()


@router.post("/{channel_id}/scrape", status_code=202)
async def trigger_scrape(channel_id: int, background_tasks: BackgroundTasks, db: DB):
    """Manually trigger a scrape for a channel."""
    result = await db.execute(select(Channel).where(Channel.id == channel_id))
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Channel not found")
    background_tasks.add_task(_run_channel_scrape, channel_id)
    return {"detail": "Scrape queued"}


@router.get("/{channel_id}/stats", response_model=ChannelStats)
async def channel_stats(channel_id: int, db: DB):
    result = await db.execute(select(Channel).where(Channel.id == channel_id))
    channel = result.scalar_one_or_none()
    if not channel:
        raise HTTPException(status_code=404, detail="Channel not found")

    msg_count = await db.scalar(
        select(func.count(Message.id)).where(Message.channel_id == channel_id)
    )
    member_count = await db.scalar(
        select(func.count(ChannelMember.id)).where(ChannelMember.channel_id == channel_id)
    )
    ioc_count = await db.scalar(
        select(func.count(IOC.id))
        .join(Message, IOC.message_id == Message.id)
        .where(Message.channel_id == channel_id)
    )

    return ChannelStats(
        channel_id=channel_id,
        message_count=msg_count or 0,
        member_count=member_count or 0,
        ioc_count=ioc_count or 0,
        last_scraped_at=channel.last_scraped_at,
    )


@router.get("/{channel_id}/jobs", response_model=list[ScrapeJobResponse])
async def channel_jobs(
    channel_id: int,
    db: DB,
    limit: int = Query(20, ge=1, le=100),
):
    result = await db.execute(
        select(ScrapeJob)
        .where(ScrapeJob.channel_id == channel_id)
        .order_by(ScrapeJob.started_at.desc())
        .limit(limit)
    )
    return result.scalars().all()

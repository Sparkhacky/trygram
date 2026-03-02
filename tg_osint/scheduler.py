"""Background scheduler: periodically re-scrapes active channels."""

from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timedelta

from sqlalchemy import select

from tg_osint.database import AsyncSessionLocal
from tg_osint.models import Channel, ScrapeStatus

logger = logging.getLogger(__name__)


async def _should_scrape(channel: Channel) -> bool:
    """Return True if the channel is due for a scrape."""
    if channel.scrape_status == ScrapeStatus.paused:
        return False
    if not channel.last_scraped_at:
        return True
    due_at = channel.last_scraped_at + timedelta(minutes=channel.scrape_interval_minutes)
    return datetime.utcnow() >= due_at


async def scheduler_loop() -> None:
    """Infinite loop that triggers scrape jobs for due channels."""
    from tg_osint.api.routes.channels import _run_channel_scrape

    logger.info("Scheduler started.")
    while True:
        try:
            async with AsyncSessionLocal() as session:
                result = await session.execute(
                    select(Channel).where(
                        Channel.scrape_status.in_([ScrapeStatus.active, ScrapeStatus.pending])
                    )
                )
                channels = result.scalars().all()

            for channel in channels:
                if await _should_scrape(channel):
                    logger.info("Scheduling scrape for channel %d (%s)", channel.id, channel.username)
                    asyncio.create_task(_run_channel_scrape(channel.id))

        except Exception as exc:
            logger.error("Scheduler error: %s", exc)

        await asyncio.sleep(60)  # check every minute

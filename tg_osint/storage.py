"""Database persistence layer: upsert channels, messages, users, IOCs."""

from __future__ import annotations

import logging
from datetime import datetime
from typing import Optional

from sqlalchemy import select, update
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.ext.asyncio import AsyncSession

from tg_osint.models import (
    Channel,
    ChannelMember,
    IOC,
    IOCType,
    Message,
    ScrapeJob,
    ScrapeStatus,
    User,
)

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Channels
# ---------------------------------------------------------------------------

async def upsert_channel(session: AsyncSession, info: dict) -> Channel:
    """Insert or update a channel from scraped metadata."""
    result = await session.execute(
        select(Channel).where(Channel.telegram_id == info["telegram_id"])
    )
    channel = result.scalar_one_or_none()

    if channel is None:
        channel = Channel(**{k: v for k, v in info.items() if hasattr(Channel, k)})
        session.add(channel)
    else:
        for k, v in info.items():
            if hasattr(Channel, k) and v is not None:
                setattr(channel, k, v)
        channel.updated_at = datetime.utcnow()

    await session.flush()
    return channel


async def set_channel_status(
    session: AsyncSession, channel_id: int, status: ScrapeStatus
) -> None:
    await session.execute(
        update(Channel)
        .where(Channel.id == channel_id)
        .values(scrape_status=status, updated_at=datetime.utcnow())
    )


# ---------------------------------------------------------------------------
# Messages
# ---------------------------------------------------------------------------

async def upsert_message(
    session: AsyncSession, channel: Channel, msg_data: dict
) -> Optional[Message]:
    """Insert a message if it doesn't already exist. Returns None if duplicate."""
    result = await session.execute(
        select(Message).where(
            Message.channel_id == channel.id,
            Message.message_id == msg_data["message_id"],
        )
    )
    existing = result.scalar_one_or_none()
    if existing:
        return None  # already saved, skip

    iocs_raw = msg_data.pop("iocs", [])
    msg = Message(
        channel_id=channel.id,
        **{k: v for k, v in msg_data.items() if hasattr(Message, k)},
    )
    session.add(msg)
    await session.flush()

    # Persist IOCs
    for ioc_data in iocs_raw:
        try:
            ioc = IOC(
                message_id=msg.id,
                ioc_type=IOCType(ioc_data["ioc_type"]),
                value=ioc_data["value"],
            )
            session.add(ioc)
        except (ValueError, KeyError) as exc:
            logger.debug("Skipping IOC %s: %s", ioc_data, exc)

    return msg


# ---------------------------------------------------------------------------
# Users / Members
# ---------------------------------------------------------------------------

async def upsert_user(session: AsyncSession, user_data: dict) -> User:
    """Insert or update a user profile."""
    result = await session.execute(
        select(User).where(User.telegram_id == user_data["telegram_id"])
    )
    user = result.scalar_one_or_none()

    if user is None:
        user = User(**{k: v for k, v in user_data.items() if hasattr(User, k)})
        session.add(user)
    else:
        for k, v in user_data.items():
            if hasattr(User, k) and v is not None:
                setattr(user, k, v)
        user.last_seen_at = datetime.utcnow()
        user.updated_at = datetime.utcnow()

    await session.flush()
    return user


async def upsert_channel_member(
    session: AsyncSession, channel: Channel, user: User, is_admin: bool = False
) -> None:
    """Create channel-member relation if not present."""
    result = await session.execute(
        select(ChannelMember).where(
            ChannelMember.channel_id == channel.id,
            ChannelMember.user_id == user.id,
        )
    )
    if result.scalar_one_or_none() is None:
        member = ChannelMember(
            channel_id=channel.id,
            user_id=user.id,
            is_admin=is_admin,
            is_bot=user.is_bot,
        )
        session.add(member)


# ---------------------------------------------------------------------------
# Scrape jobs
# ---------------------------------------------------------------------------

async def start_scrape_job(session: AsyncSession, channel_id: int) -> ScrapeJob:
    job = ScrapeJob(channel_id=channel_id, status="running")
    session.add(job)
    await session.flush()
    return job


async def finish_scrape_job(
    session: AsyncSession,
    job: ScrapeJob,
    *,
    messages_scraped: int = 0,
    members_scraped: int = 0,
    iocs_found: int = 0,
    error: Optional[str] = None,
) -> None:
    job.finished_at = datetime.utcnow()
    job.messages_scraped = messages_scraped
    job.members_scraped = members_scraped
    job.iocs_found = iocs_found
    job.status = "error" if error else "success"
    job.error_message = error

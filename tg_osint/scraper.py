"""Telethon-based Telegram scraper.

Connects to the Telegram MTProto API using user credentials and extracts:
- Channel/group metadata
- Messages (text, media info, links, hashtags, mentions, reactions)
- Member lists (for groups with accessible participant lists)
- IOCs embedded in messages (domains, IPs, hashes, URLs, etc.)
"""

from __future__ import annotations

import asyncio
import logging
import os
import re
from datetime import datetime, timezone
from typing import AsyncIterator, Optional
from urllib.parse import urlparse

from telethon import TelegramClient
from telethon.errors import (
    ChannelPrivateError,
    ChatAdminRequiredError,
    FloodWaitError,
    UsernameInvalidError,
    UsernameNotOccupiedError,
)
from telethon.tl.functions.channels import GetFullChannelRequest
from telethon.tl.types import (
    Channel as TLChannel,
    ChannelFull,
    Chat,
    Message as TLMessage,
    MessageEntityMention,
    MessageEntityUrl,
    MessageEntityHashtag,
    MessageEntityEmail,
    PeerChannel,
    PeerUser,
    User as TLUser,
)

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# IOC extraction patterns
# ---------------------------------------------------------------------------
_IOC_PATTERNS: dict[str, re.Pattern] = {
    "hash_md5": re.compile(r"\b[a-fA-F0-9]{32}\b"),
    "hash_sha1": re.compile(r"\b[a-fA-F0-9]{40}\b"),
    "hash_sha256": re.compile(r"\b[a-fA-F0-9]{64}\b"),
    "ip": re.compile(
        r"\b(?:(?:25[0-5]|2[0-4]\d|[01]?\d\d?)\.){3}(?:25[0-5]|2[0-4]\d|[01]?\d\d?)\b"
    ),
    "bitcoin": re.compile(r"\b[13][a-km-zA-HJ-NP-Z1-9]{25,34}\b"),
    "email": re.compile(r"\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b"),
}

_PRIVATE_IP_RANGES = re.compile(
    r"^(10\.|172\.(1[6-9]|2\d|3[01])\.|192\.168\.|127\.|0\.)"
)


def _extract_iocs(text: str) -> list[dict]:
    """Extract IOCs from raw message text."""
    iocs: list[dict] = []
    seen: set[str] = set()

    for ioc_type, pattern in _IOC_PATTERNS.items():
        for match in pattern.finditer(text):
            value = match.group(0)
            # Skip private IPs
            if ioc_type == "ip" and _PRIVATE_IP_RANGES.match(value):
                continue
            key = f"{ioc_type}:{value}"
            if key not in seen:
                seen.add(key)
                iocs.append({"ioc_type": ioc_type, "value": value})

    return iocs


def _extract_urls(text: str) -> list[str]:
    """Extract URLs from plain text (fallback when no entities available)."""
    url_pattern = re.compile(
        r"https?://[^\s\]\[\"'<>{}|\\^`]+"
    )
    return url_pattern.findall(text)


def _classify_channel_type(entity) -> str:
    if isinstance(entity, TLChannel):
        if entity.megagroup:
            return "supergroup"
        elif entity.broadcast:
            return "channel"
        return "group"
    if isinstance(entity, Chat):
        return "group"
    if isinstance(entity, TLUser):
        return "user"
    return "channel"


# ---------------------------------------------------------------------------
# Client wrapper
# ---------------------------------------------------------------------------

class TelegramScraper:
    """Thin wrapper around TelegramClient for structured data extraction."""

    def __init__(
        self,
        session_name: str = "tg_osint",
        api_id: Optional[int] = None,
        api_hash: Optional[str] = None,
    ) -> None:
        self.api_id = api_id or int(os.environ["TG_API_ID"])
        self.api_hash = api_hash or os.environ["TG_API_HASH"]
        self.session_name = session_name
        self._client: Optional[TelegramClient] = None

    async def __aenter__(self) -> "TelegramScraper":
        await self.connect()
        return self

    async def __aexit__(self, *_) -> None:
        await self.disconnect()

    async def connect(self) -> None:
        self._client = TelegramClient(
            self.session_name,
            self.api_id,
            self.api_hash,
        )
        await self._client.start()
        logger.info("Telegram client connected.")

    async def disconnect(self) -> None:
        if self._client:
            await self._client.disconnect()
            logger.info("Telegram client disconnected.")

    # ------------------------------------------------------------------
    # Channel metadata
    # ------------------------------------------------------------------

    async def get_channel_info(self, identifier: str | int) -> dict | None:
        """Return a dict with channel metadata or None on failure."""
        if not self._client:
            raise RuntimeError("Client not connected.")
        try:
            entity = await self._client.get_entity(identifier)
        except (UsernameInvalidError, UsernameNotOccupiedError, ChannelPrivateError) as exc:
            logger.warning("Cannot resolve %s: %s", identifier, exc)
            return None
        except Exception as exc:
            logger.error("Unexpected error resolving %s: %s", identifier, exc)
            return None

        channel_type = _classify_channel_type(entity)

        info: dict = {
            "telegram_id": entity.id,
            "channel_type": channel_type,
            "title": getattr(entity, "title", None) or getattr(entity, "username", str(entity.id)),
            "username": getattr(entity, "username", None),
            "is_verified": getattr(entity, "verified", False),
            "is_scam": getattr(entity, "scam", False),
            "is_fake": getattr(entity, "fake", False),
            "member_count": None,
            "description": None,
        }

        # Try to fetch full channel info for description + member count
        if isinstance(entity, (TLChannel, Chat)):
            try:
                full = await self._client(GetFullChannelRequest(entity))
                full_chat: ChannelFull = full.full_chat
                info["description"] = full_chat.about or None
                info["member_count"] = full_chat.participants_count
            except (ChatAdminRequiredError, ChannelPrivateError):
                pass
            except Exception as exc:
                logger.debug("Could not fetch full channel for %s: %s", identifier, exc)

        return info

    # ------------------------------------------------------------------
    # Messages
    # ------------------------------------------------------------------

    async def iter_messages(
        self,
        identifier: str | int,
        limit: int = 500,
        min_id: int = 0,
    ) -> AsyncIterator[dict]:
        """Async-iterate structured message dicts from a channel."""
        if not self._client:
            raise RuntimeError("Client not connected.")

        try:
            async for msg in self._client.iter_messages(
                identifier,
                limit=limit,
                min_id=min_id,
                reverse=True,
            ):
                if not isinstance(msg, TLMessage):
                    continue
                yield self._parse_message(msg)
        except FloodWaitError as exc:
            logger.warning("FloodWait: sleeping %ds", exc.seconds)
            await asyncio.sleep(exc.seconds)
        except (ChannelPrivateError, ChatAdminRequiredError) as exc:
            logger.warning("Cannot access messages for %s: %s", identifier, exc)
        except Exception as exc:
            logger.error("Error iterating messages for %s: %s", identifier, exc)

    def _parse_message(self, msg: TLMessage) -> dict:
        """Convert a raw TLMessage to a structured dict."""
        text = msg.message or ""

        # Sender info
        sender_id: Optional[int] = None
        sender_username: Optional[str] = None
        if msg.sender_id:
            sender_id = msg.sender_id
        if msg.sender and hasattr(msg.sender, "username"):
            sender_username = msg.sender.username

        # Entities
        links: list[str] = []
        hashtags: list[str] = []
        mentions: list[str] = []
        entities_raw: list[dict] = []

        if msg.entities:
            for ent in msg.entities:
                offset, length = ent.offset, ent.length
                chunk = text[offset: offset + length]
                entities_raw.append({"type": type(ent).__name__, "value": chunk})
                if isinstance(ent, MessageEntityUrl):
                    links.append(chunk)
                elif isinstance(ent, MessageEntityHashtag):
                    hashtags.append(chunk)
                elif isinstance(ent, MessageEntityMention):
                    mentions.append(chunk)
                elif isinstance(ent, MessageEntityEmail):
                    pass  # captured by IOC extractor

        if not links and text:
            links = _extract_urls(text)

        # Forward info
        is_forwarded = bool(msg.fwd_from)
        fwd_channel_id: Optional[int] = None
        fwd_msg_id: Optional[int] = None
        if msg.fwd_from:
            if hasattr(msg.fwd_from, "channel_id"):
                fwd_channel_id = msg.fwd_from.channel_id
            fwd_msg_id = getattr(msg.fwd_from, "channel_post", None)

        # Media
        has_media = bool(msg.media)
        media_type: Optional[str] = type(msg.media).__name__ if msg.media else None

        # Reactions
        reactions: Optional[dict] = None
        if msg.reactions:
            reactions = {
                r.reaction.emoticon: r.count
                for r in msg.reactions.results
                if hasattr(r.reaction, "emoticon")
            }

        # IOCs
        iocs = _extract_iocs(text)
        # Also scan extracted links for domains
        for link in links:
            try:
                parsed = urlparse(link)
                domain = parsed.netloc.lower()
                if domain and domain not in [i["value"] for i in iocs]:
                    iocs.append({"ioc_type": "domain", "value": domain})
            except Exception:
                pass

        return {
            "message_id": msg.id,
            "sender_id": sender_id,
            "sender_username": sender_username,
            "text": text,
            "raw_text": msg.message,
            "views": msg.views or 0,
            "forwards": msg.forwards or 0,
            "replies": (msg.replies.replies if msg.replies else 0),
            "reactions": reactions,
            "has_media": has_media,
            "media_type": media_type,
            "is_forwarded": is_forwarded,
            "forward_from_channel_id": fwd_channel_id,
            "forward_from_message_id": fwd_msg_id,
            "reply_to_message_id": (
                msg.reply_to.reply_to_msg_id if msg.reply_to else None
            ),
            "entities": entities_raw,
            "links": links,
            "hashtags": hashtags,
            "mentions": mentions,
            "message_date": msg.date.replace(tzinfo=None) if msg.date else datetime.utcnow(),
            "iocs": iocs,
        }

    # ------------------------------------------------------------------
    # Members
    # ------------------------------------------------------------------

    async def iter_members(
        self,
        identifier: str | int,
        limit: int = 5000,
    ) -> AsyncIterator[dict]:
        """Iterate participant dicts for a group/supergroup."""
        if not self._client:
            raise RuntimeError("Client not connected.")
        try:
            async for user in self._client.iter_participants(identifier, limit=limit):
                if not isinstance(user, TLUser):
                    continue
                yield {
                    "telegram_id": user.id,
                    "username": user.username,
                    "first_name": user.first_name,
                    "last_name": user.last_name,
                    "phone": getattr(user, "phone", None),
                    "is_bot": user.bot,
                    "is_verified": user.verified,
                    "is_scam": getattr(user, "scam", False),
                    "is_fake": getattr(user, "fake", False),
                    "language_code": getattr(user, "lang_code", None),
                }
        except ChatAdminRequiredError:
            logger.warning("Admin required to list members of %s", identifier)
        except FloodWaitError as exc:
            logger.warning("FloodWait: sleeping %ds", exc.seconds)
            await asyncio.sleep(exc.seconds)
        except Exception as exc:
            logger.error("Error iterating members for %s: %s", identifier, exc)

"""Pydantic schemas for request/response validation."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Channel schemas
# ---------------------------------------------------------------------------

class ChannelCreate(BaseModel):
    identifier: str = Field(..., description="Username (e.g. @durov) or t.me link")
    scrape_interval_minutes: int = Field(60, ge=5, le=10080)


class ChannelResponse(BaseModel):
    id: int
    telegram_id: int
    username: Optional[str]
    title: str
    description: Optional[str]
    channel_type: str
    member_count: Optional[int]
    is_verified: bool
    is_scam: bool
    scrape_status: str
    last_scraped_at: Optional[datetime]
    scrape_interval_minutes: int
    created_at: datetime

    model_config = {"from_attributes": True}


class ChannelStats(BaseModel):
    channel_id: int
    message_count: int
    member_count: int
    ioc_count: int
    last_scraped_at: Optional[datetime]


# ---------------------------------------------------------------------------
# Message schemas
# ---------------------------------------------------------------------------

class MessageResponse(BaseModel):
    id: int
    message_id: int
    channel_id: int
    sender_id: Optional[int]
    sender_username: Optional[str]
    text: Optional[str]
    views: int
    forwards: int
    replies: int
    has_media: bool
    media_type: Optional[str]
    is_forwarded: bool
    links: Optional[list[str]]
    hashtags: Optional[list[str]]
    mentions: Optional[list[str]]
    message_date: datetime
    scraped_at: datetime

    model_config = {"from_attributes": True}


# ---------------------------------------------------------------------------
# User / member schemas
# ---------------------------------------------------------------------------

class UserResponse(BaseModel):
    id: int
    telegram_id: int
    username: Optional[str]
    first_name: Optional[str]
    last_name: Optional[str]
    is_bot: bool
    is_verified: bool
    is_scam: bool
    breach_count: int
    risk_score: float
    tags: Optional[list[Any]]
    first_seen_at: datetime
    last_seen_at: datetime

    model_config = {"from_attributes": True}


# ---------------------------------------------------------------------------
# IOC schemas
# ---------------------------------------------------------------------------

class IOCResponse(BaseModel):
    id: int
    message_id: int
    ioc_type: str
    value: str
    vt_score: Optional[str]
    is_malicious: Optional[bool]
    threat_names: Optional[list[str]]
    first_seen_at: datetime

    model_config = {"from_attributes": True}


class IOCEnrichRequest(BaseModel):
    ioc_id: int


# ---------------------------------------------------------------------------
# Alert schemas
# ---------------------------------------------------------------------------

class AlertCreate(BaseModel):
    channel_id: int
    name: str
    keywords: list[str]
    regex_pattern: Optional[str] = None
    notify_webhook: Optional[str] = None


class AlertResponse(BaseModel):
    id: int
    channel_id: int
    name: str
    keywords: list[Any]
    regex_pattern: Optional[str]
    is_active: bool
    match_count: int
    last_triggered_at: Optional[datetime]
    created_at: datetime

    model_config = {"from_attributes": True}


# ---------------------------------------------------------------------------
# Search
# ---------------------------------------------------------------------------

class SearchRequest(BaseModel):
    query: str = Field(..., min_length=2)
    channel_ids: Optional[list[int]] = None
    limit: int = Field(50, ge=1, le=500)
    offset: int = Field(0, ge=0)


class SearchResponse(BaseModel):
    total: int
    results: list[MessageResponse]


# ---------------------------------------------------------------------------
# Scrape job schemas
# ---------------------------------------------------------------------------

class ScrapeJobResponse(BaseModel):
    id: int
    channel_id: int
    started_at: datetime
    finished_at: Optional[datetime]
    messages_scraped: int
    iocs_found: int
    status: str
    error_message: Optional[str]

    model_config = {"from_attributes": True}


# ---------------------------------------------------------------------------
# Stats
# ---------------------------------------------------------------------------

class DashboardStats(BaseModel):
    total_channels: int
    active_channels: int
    total_messages: int
    total_users: int
    total_iocs: int
    malicious_iocs: int
    recent_jobs: list[ScrapeJobResponse]

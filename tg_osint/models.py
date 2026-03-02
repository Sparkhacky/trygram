"""SQLAlchemy database models for TG-OSINT."""

from datetime import datetime
from typing import Optional

from sqlalchemy import (
    BigInteger,
    Boolean,
    Column,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    JSON,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, relationship
import enum


class Base(DeclarativeBase):
    pass


class ChannelType(str, enum.Enum):
    channel = "channel"
    group = "group"
    supergroup = "supergroup"
    user = "user"


class ScrapeStatus(str, enum.Enum):
    pending = "pending"
    active = "active"
    paused = "paused"
    error = "error"


class IOCType(str, enum.Enum):
    domain = "domain"
    ip = "ip"
    url = "url"
    hash_md5 = "hash_md5"
    hash_sha1 = "hash_sha1"
    hash_sha256 = "hash_sha256"
    email = "email"
    bitcoin = "bitcoin"
    phone = "phone"


class Channel(Base):
    """A monitored Telegram channel or group."""

    __tablename__ = "channels"

    id = Column(Integer, primary_key=True, autoincrement=True)
    telegram_id = Column(BigInteger, unique=True, nullable=False)
    username = Column(String(255), nullable=True)
    title = Column(String(512), nullable=False)
    description = Column(Text, nullable=True)
    channel_type = Column(Enum(ChannelType), nullable=False, default=ChannelType.channel)
    member_count = Column(Integer, nullable=True)
    is_verified = Column(Boolean, default=False)
    is_scam = Column(Boolean, default=False)
    is_fake = Column(Boolean, default=False)
    photo_url = Column(String(1024), nullable=True)
    invite_link = Column(String(512), nullable=True)
    language = Column(String(10), nullable=True)
    country = Column(String(100), nullable=True)
    scrape_status = Column(Enum(ScrapeStatus), default=ScrapeStatus.pending)
    last_scraped_at = Column(DateTime, nullable=True)
    scrape_interval_minutes = Column(Integer, default=60)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    messages = relationship("Message", back_populates="channel", lazy="dynamic")
    members = relationship("ChannelMember", back_populates="channel", lazy="dynamic")
    alerts = relationship("Alert", back_populates="channel", lazy="dynamic")

    __table_args__ = (
        Index("ix_channels_username", "username"),
        Index("ix_channels_scrape_status", "scrape_status"),
    )

    def __repr__(self):
        return f"<Channel {self.username or self.telegram_id}>"


class Message(Base):
    """A scraped Telegram message."""

    __tablename__ = "messages"

    id = Column(Integer, primary_key=True, autoincrement=True)
    channel_id = Column(Integer, ForeignKey("channels.id"), nullable=False)
    message_id = Column(BigInteger, nullable=False)
    sender_id = Column(BigInteger, nullable=True)
    sender_username = Column(String(255), nullable=True)
    sender_name = Column(String(512), nullable=True)
    text = Column(Text, nullable=True)
    raw_text = Column(Text, nullable=True)
    views = Column(Integer, default=0)
    forwards = Column(Integer, default=0)
    replies = Column(Integer, default=0)
    reactions = Column(JSON, nullable=True)
    has_media = Column(Boolean, default=False)
    media_type = Column(String(50), nullable=True)
    media_url = Column(String(1024), nullable=True)
    is_forwarded = Column(Boolean, default=False)
    forward_from_channel_id = Column(BigInteger, nullable=True)
    forward_from_message_id = Column(BigInteger, nullable=True)
    reply_to_message_id = Column(BigInteger, nullable=True)
    entities = Column(JSON, nullable=True)
    links = Column(JSON, nullable=True)
    hashtags = Column(JSON, nullable=True)
    mentions = Column(JSON, nullable=True)
    language = Column(String(10), nullable=True)
    sentiment_score = Column(Float, nullable=True)
    message_date = Column(DateTime, nullable=False)
    scraped_at = Column(DateTime, default=datetime.utcnow)

    channel = relationship("Channel", back_populates="messages")
    iocs = relationship("IOC", back_populates="message", lazy="dynamic")

    __table_args__ = (
        UniqueConstraint("channel_id", "message_id", name="uq_channel_message"),
        Index("ix_messages_channel_id", "channel_id"),
        Index("ix_messages_message_date", "message_date"),
        Index("ix_messages_sender_id", "sender_id"),
    )

    def __repr__(self):
        return f"<Message {self.message_id} in Channel {self.channel_id}>"


class User(Base):
    """A Telegram user observed during scraping."""

    __tablename__ = "users"

    id = Column(Integer, primary_key=True, autoincrement=True)
    telegram_id = Column(BigInteger, unique=True, nullable=False)
    username = Column(String(255), nullable=True)
    first_name = Column(String(255), nullable=True)
    last_name = Column(String(255), nullable=True)
    phone = Column(String(50), nullable=True)
    bio = Column(Text, nullable=True)
    is_bot = Column(Boolean, default=False)
    is_verified = Column(Boolean, default=False)
    is_scam = Column(Boolean, default=False)
    is_fake = Column(Boolean, default=False)
    photo_url = Column(String(1024), nullable=True)
    language_code = Column(String(10), nullable=True)
    # Enrichment fields
    breach_count = Column(Integer, default=0)
    breach_sources = Column(JSON, nullable=True)
    risk_score = Column(Float, default=0.0)
    tags = Column(JSON, nullable=True)
    notes = Column(Text, nullable=True)
    first_seen_at = Column(DateTime, default=datetime.utcnow)
    last_seen_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    channel_memberships = relationship("ChannelMember", back_populates="user", lazy="dynamic")

    __table_args__ = (
        Index("ix_users_username", "username"),
        Index("ix_users_risk_score", "risk_score"),
    )

    def __repr__(self):
        return f"<User {self.username or self.telegram_id}>"


class ChannelMember(Base):
    """Membership relation between a User and a Channel."""

    __tablename__ = "channel_members"

    id = Column(Integer, primary_key=True, autoincrement=True)
    channel_id = Column(Integer, ForeignKey("channels.id"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    is_admin = Column(Boolean, default=False)
    is_bot = Column(Boolean, default=False)
    joined_at = Column(DateTime, nullable=True)
    left_at = Column(DateTime, nullable=True)
    scraped_at = Column(DateTime, default=datetime.utcnow)

    channel = relationship("Channel", back_populates="members")
    user = relationship("User", back_populates="channel_memberships")

    __table_args__ = (
        UniqueConstraint("channel_id", "user_id", name="uq_channel_user"),
        Index("ix_channel_members_channel_id", "channel_id"),
        Index("ix_channel_members_user_id", "user_id"),
    )


class IOC(Base):
    """Indicator of Compromise extracted from messages."""

    __tablename__ = "iocs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    message_id = Column(Integer, ForeignKey("messages.id"), nullable=False)
    ioc_type = Column(Enum(IOCType), nullable=False)
    value = Column(String(2048), nullable=False)
    # Enrichment
    vt_score = Column(String(20), nullable=True)        # e.g. "3/72"
    vt_permalink = Column(String(1024), nullable=True)
    vt_last_checked = Column(DateTime, nullable=True)
    is_malicious = Column(Boolean, nullable=True)
    threat_names = Column(JSON, nullable=True)
    first_seen_at = Column(DateTime, default=datetime.utcnow)

    message = relationship("Message", back_populates="iocs")

    __table_args__ = (
        Index("ix_iocs_ioc_type", "ioc_type"),
        Index("ix_iocs_value", "value"),
        Index("ix_iocs_is_malicious", "is_malicious"),
    )

    def __repr__(self):
        return f"<IOC {self.ioc_type}: {self.value}>"


class Alert(Base):
    """Keyword / pattern based alert triggered on a channel."""

    __tablename__ = "alerts"

    id = Column(Integer, primary_key=True, autoincrement=True)
    channel_id = Column(Integer, ForeignKey("channels.id"), nullable=False)
    name = Column(String(255), nullable=False)
    keywords = Column(JSON, nullable=False)    # list of keyword strings
    regex_pattern = Column(String(1024), nullable=True)
    is_active = Column(Boolean, default=True)
    notify_webhook = Column(String(1024), nullable=True)
    match_count = Column(Integer, default=0)
    last_triggered_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    channel = relationship("Channel", back_populates="alerts")

    __table_args__ = (Index("ix_alerts_channel_id", "channel_id"),)


class ScrapeJob(Base):
    """Log of individual scrape runs for observability."""

    __tablename__ = "scrape_jobs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    channel_id = Column(Integer, ForeignKey("channels.id"), nullable=False)
    started_at = Column(DateTime, default=datetime.utcnow)
    finished_at = Column(DateTime, nullable=True)
    messages_scraped = Column(Integer, default=0)
    members_scraped = Column(Integer, default=0)
    iocs_found = Column(Integer, default=0)
    status = Column(String(50), default="running")   # running | success | error
    error_message = Column(Text, nullable=True)

    __table_args__ = (
        Index("ix_scrape_jobs_channel_id", "channel_id"),
        Index("ix_scrape_jobs_started_at", "started_at"),
    )

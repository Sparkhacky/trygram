"""Integration tests for the FastAPI application (in-memory SQLite)."""

import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport

from tg_osint.api.main import app
from tg_osint.database import init_db, engine
from tg_osint.models import Base


@pytest_asyncio.fixture(autouse=True)
async def setup_db():
    """Reset database before each test."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    yield


@pytest_asyncio.fixture
async def client():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c


@pytest.mark.asyncio
async def test_health(client):
    resp = await client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


@pytest.mark.asyncio
async def test_stats_empty(client):
    resp = await client.get("/api/v1/stats")
    assert resp.status_code == 200
    data = resp.json()
    assert data["total_channels"] == 0
    assert data["total_messages"] == 0


@pytest.mark.asyncio
async def test_list_channels_empty(client):
    resp = await client.get("/api/v1/channels")
    assert resp.status_code == 200
    assert resp.json() == []


@pytest.mark.asyncio
async def test_list_iocs_empty(client):
    resp = await client.get("/api/v1/iocs")
    assert resp.status_code == 200
    assert resp.json() == []


@pytest.mark.asyncio
async def test_search_requires_query(client):
    resp = await client.get("/api/v1/messages/search?q=ab")
    assert resp.status_code == 200
    data = resp.json()
    assert "total" in data
    assert "results" in data


@pytest.mark.asyncio
async def test_get_nonexistent_channel(client):
    resp = await client.get("/api/v1/channels/999")
    assert resp.status_code == 404

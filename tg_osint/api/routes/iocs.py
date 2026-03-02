"""IOC endpoints with optional VirusTotal enrichment."""

from __future__ import annotations

from typing import Annotated, Optional

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from tg_osint.api.schemas import IOCResponse
from tg_osint.database import get_db
from tg_osint.enrichment import enrich_ioc
from tg_osint.models import IOC

router = APIRouter(prefix="/iocs", tags=["iocs"])
DB = Annotated[AsyncSession, Depends(get_db)]


@router.get("/", response_model=list[IOCResponse])
async def list_iocs(
    db: DB,
    ioc_type: Optional[str] = Query(None),
    is_malicious: Optional[bool] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
):
    query = select(IOC).order_by(IOC.first_seen_at.desc()).offset(skip).limit(limit)
    if ioc_type:
        query = query.where(IOC.ioc_type == ioc_type)
    if is_malicious is not None:
        query = query.where(IOC.is_malicious == is_malicious)
    result = await db.execute(query)
    return result.scalars().all()


@router.get("/{ioc_id}", response_model=IOCResponse)
async def get_ioc(ioc_id: int, db: DB):
    result = await db.execute(select(IOC).where(IOC.id == ioc_id))
    ioc = result.scalar_one_or_none()
    if not ioc:
        raise HTTPException(status_code=404, detail="IOC not found")
    return ioc


@router.post("/{ioc_id}/enrich", response_model=IOCResponse)
async def enrich_ioc_endpoint(ioc_id: int, db: DB):
    """Enrich a single IOC with VirusTotal data."""
    result = await db.execute(select(IOC).where(IOC.id == ioc_id))
    ioc = result.scalar_one_or_none()
    if not ioc:
        raise HTTPException(status_code=404, detail="IOC not found")

    enrichment = await enrich_ioc(ioc.ioc_type.value, ioc.value)
    if enrichment:
        from datetime import datetime
        for k, v in enrichment.items():
            if hasattr(IOC, k):
                setattr(ioc, k, v)
        ioc.vt_last_checked = datetime.utcnow()
        await db.commit()
        await db.refresh(ioc)

    return ioc


@router.post("/enrich-all", status_code=202)
async def enrich_all_iocs(background_tasks: BackgroundTasks, db: DB):
    """Queue enrichment for all un-enriched IOCs."""

    async def _bulk_enrich():
        from tg_osint.database import AsyncSessionLocal
        from datetime import datetime

        async with AsyncSessionLocal() as session:
            result = await session.execute(
                select(IOC).where(IOC.vt_last_checked == None).limit(500)  # noqa: E711
            )
            iocs = result.scalars().all()
            for ioc in iocs:
                enrichment = await enrich_ioc(ioc.ioc_type.value, ioc.value)
                if enrichment:
                    for k, v in enrichment.items():
                        if hasattr(IOC, k):
                            setattr(ioc, k, v)
                    ioc.vt_last_checked = datetime.utcnow()
            await session.commit()

    background_tasks.add_task(_bulk_enrich)
    return {"detail": "Bulk enrichment queued"}

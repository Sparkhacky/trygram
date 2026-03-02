"""IOC enrichment via VirusTotal API (v3)."""

from __future__ import annotations

import logging
import os
from typing import Optional

import httpx

logger = logging.getLogger(__name__)

VT_API_KEY = os.getenv("VIRUSTOTAL_API_KEY", "")
VT_BASE = "https://www.virustotal.com/api/v3"


async def enrich_ioc(ioc_type: str, value: str) -> Optional[dict]:
    """Query VirusTotal for a single IOC. Returns enrichment dict or None."""
    if not VT_API_KEY:
        return None

    endpoint_map = {
        "domain": f"{VT_BASE}/domains/{value}",
        "ip": f"{VT_BASE}/ip_addresses/{value}",
        "url": f"{VT_BASE}/urls/{_b64url(value)}",
        "hash_md5": f"{VT_BASE}/files/{value}",
        "hash_sha1": f"{VT_BASE}/files/{value}",
        "hash_sha256": f"{VT_BASE}/files/{value}",
    }
    endpoint = endpoint_map.get(ioc_type)
    if not endpoint:
        return None

    headers = {"x-apikey": VT_API_KEY}
    try:
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.get(endpoint, headers=headers)
            if resp.status_code == 404:
                return None
            resp.raise_for_status()
            data = resp.json()
    except Exception as exc:
        logger.warning("VT enrichment failed for %s %s: %s", ioc_type, value, exc)
        return None

    stats = (
        data.get("data", {})
        .get("attributes", {})
        .get("last_analysis_stats", {})
    )
    malicious = stats.get("malicious", 0)
    total = sum(stats.values()) if stats else 0
    names = (
        data.get("data", {})
        .get("attributes", {})
        .get("popular_threat_classification", {})
        .get("suggested_threat_label", None)
    )
    permalink = f"https://www.virustotal.com/gui/{'domain' if ioc_type=='domain' else 'ip-address' if ioc_type=='ip' else 'file'}/{value}"

    return {
        "vt_score": f"{malicious}/{total}" if total else None,
        "vt_permalink": permalink,
        "is_malicious": malicious > 0,
        "threat_names": [names] if names else [],
    }


def _b64url(value: str) -> str:
    import base64
    return base64.urlsafe_b64encode(value.encode()).decode().rstrip("=")

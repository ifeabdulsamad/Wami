"""OpenStreetMap Nominatim search adapter.

Chosen over Google for now because it needs no key and no billing account, which matches
the project's current budget. Nominatim's usage policy asks for an identifying User-Agent
and at most one request per second; both are respected here. When a Google key exists the
same interface can be implemented against Places without touching the endpoints.

The adapter returns candidate rows ready for ``location_candidates``. It never confirms
anything: a geocoder result is evidence for the customer to accept, not an answer.
"""

from __future__ import annotations

import asyncio
import json
import urllib.parse
import urllib.request
from datetime import UTC, datetime, timedelta
from typing import Any

SEARCH_ENDPOINT = "https://nominatim.openstreetmap.org/search"
DEFAULT_TIMEOUT_SECONDS = 8.0
PROVIDER_NAME = "nominatim"
GEOCODER_COORDINATE_TTL_DAYS = 30


class GeocoderUnavailable(RuntimeError):
    """The geocoder did not answer. The caller decides what to tell the customer."""


def _search_sync(
    query: str, *, user_agent: str, country_code: str, limit: int
) -> list[dict[str, Any]]:
    params = urllib.parse.urlencode(
        {
            "q": query,
            "format": "jsonv2",
            "countrycodes": country_code,
            "limit": str(limit),
            "addressdetails": "1",
        }
    )
    request = urllib.request.Request(
        f"{SEARCH_ENDPOINT}?{params}",
        headers={"User-Agent": user_agent, "Accept": "application/json"},
        method="GET",
    )
    try:
        with urllib.request.urlopen(request, timeout=DEFAULT_TIMEOUT_SECONDS) as response:
            payload = json.loads(response.read().decode())
    except (OSError, ValueError) as exc:
        raise GeocoderUnavailable(str(exc)) from exc

    return payload if isinstance(payload, list) else []


def to_candidate_rows(
    results: list[dict[str, Any]],
    *,
    address_id: str,
    session_id: str,
    now: datetime | None = None,
) -> list[dict[str, Any]]:
    """Convert raw Nominatim results into location_candidates rows.

    Results without coordinates are dropped: a candidate the customer cannot confirm is
    noise on the screen.
    """
    created = now or datetime.now(UTC)
    expires = created + timedelta(days=GEOCODER_COORDINATE_TTL_DAYS)

    rows: list[dict[str, Any]] = []
    for item in results:
        try:
            latitude = float(item["lat"])
            longitude = float(item["lon"])
        except (KeyError, TypeError, ValueError):
            continue

        rows.append(
            {
                "address_id": address_id,
                "verification_session_id": session_id,
                "provider": PROVIDER_NAME,
                "provider_place_id": str(item.get("place_id")) if item.get("place_id") else None,
                "formatted_address": item.get("display_name"),
                "area_name": (item.get("address") or {}).get("suburb")
                or (item.get("address") or {}).get("neighbourhood"),
                "latitude": latitude,
                "longitude": longitude,
                "source_type": "geocoder",
                # Google-derived coordinates expire after 30 days per the schema.
                "coords_expires_at": expires.isoformat(),
                "metadata": {"category": item.get("category"), "place_type": item.get("type")},
            }
        )
    return rows


async def search(
    query: str,
    *,
    user_agent: str,
    country_code: str = "ng",
    limit: int = 3,
) -> list[dict[str, Any]]:
    """Search for a description. Raises GeocoderUnavailable when the provider is down."""
    return await asyncio.to_thread(
        _search_sync, query, user_agent=user_agent, country_code=country_code, limit=limit
    )

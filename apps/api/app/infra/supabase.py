"""Supabase readiness probe.

Readiness is a live question, not a configuration question: credentials can be
present while the project is unreachable, paused, or missing its schema. The probe
makes one authenticated request to the PostgREST root and reports only a boolean.
It never returns, logs, or embeds credential values.

Standard library only, so the runtime dependency set does not change.
"""

from __future__ import annotations

import asyncio
import time
import urllib.error
import urllib.request

PROBE_TIMEOUT_SECONDS = 2.0
"""Short on purpose. This is a readiness display, never a liveness probe."""

CACHE_TTL_SECONDS = 10.0
"""The endpoint is public, so it must not turn every hit into a Supabase request."""

_cache: tuple[str, float, bool] | None = None


def _probe_sync(base_url: str, api_key: str) -> bool:
    request = urllib.request.Request(
        f"{base_url.rstrip('/')}/rest/v1/",
        headers={"apikey": api_key, "Accept": "application/json"},
        method="GET",
    )
    try:
        with urllib.request.urlopen(request, timeout=PROBE_TIMEOUT_SECONDS) as response:
            return 200 <= response.status < 300
    except (urllib.error.URLError, OSError, ValueError):
        return False


async def database_ready(base_url: str | None, api_key: str | None) -> bool:
    """Return True only when Supabase answers the authenticated request."""
    global _cache
    if not base_url or not api_key:
        return False

    now = time.monotonic()
    if _cache is not None and _cache[0] == base_url and now - _cache[1] < CACHE_TTL_SECONDS:
        return _cache[2]

    result = await asyncio.to_thread(_probe_sync, base_url, api_key)
    _cache = (base_url, now, result)
    return result


def clear_cache() -> None:
    """Drop the cached readiness result. Used by tests."""
    global _cache
    _cache = None

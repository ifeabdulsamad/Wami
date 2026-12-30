"""Minimal PostgREST client.

The backend talks to Supabase through PostgREST with the server-side secret key, which
bypasses Row Level Security. That is only acceptable because every query here is scoped
by the backend itself. RLS policies (0003) exist for the browser-facing anon key.

Standard library only, matching the readiness probe, so no runtime dependency is added.
"""

from __future__ import annotations

import asyncio
import json
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

DEFAULT_TIMEOUT_SECONDS = 10.0


class PostgrestError(RuntimeError):
    """A PostgREST or Postgres error with the parts needed to map it to an API error."""

    def __init__(
        self,
        *,
        status: int,
        code: str = "unknown",
        message: str = "database request failed",
        details: str | None = None,
    ) -> None:
        self.status = status
        self.code = code
        self.message = message
        self.details = details
        super().__init__(f"{status} {code}: {message}")


class PostgrestClient:
    """Async CRUD over PostgREST. One instance per request is cheap."""

    def __init__(
        self, base_url: str, api_key: str, timeout: float = DEFAULT_TIMEOUT_SECONDS
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._api_key = api_key
        self._timeout = timeout

    # -- plumbing ----------------------------------------------------------

    def _request_sync(
        self,
        method: str,
        table: str,
        *,
        params: dict[str, str] | None = None,
        body: Any = None,
        prefer: str | None = None,
    ) -> Any:
        query = f"?{urllib.parse.urlencode(params, safe='(),.:*')}" if params else ""
        url = f"{self._base_url}/rest/v1/{table}{query}"

        headers = {
            "apikey": self._api_key,
            "Authorization": f"Bearer {self._api_key}",
            "Accept": "application/json",
        }
        data: bytes | None = None
        if body is not None:
            headers["Content-Type"] = "application/json"
            data = json.dumps(body).encode()
        if prefer:
            headers["Prefer"] = prefer

        request = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(request, timeout=self._timeout) as response:
                raw = response.read().decode() or "null"
                return json.loads(raw) if raw.strip() else None
        except urllib.error.HTTPError as exc:
            payload: dict[str, Any] = {}
            try:
                payload = json.loads(exc.read().decode() or "{}")
            except (ValueError, OSError):
                payload = {}
            raise PostgrestError(
                status=exc.code,
                code=str(payload.get("code") or "unknown"),
                message=str(payload.get("message") or exc.reason),
                details=payload.get("details"),
            ) from exc
        except (urllib.error.URLError, OSError) as exc:
            raise PostgrestError(status=503, code="database_unreachable", message=str(exc)) from exc

    async def _request(self, method: str, table: str, **kwargs: Any) -> Any:
        return await asyncio.to_thread(self._request_sync, method, table, **kwargs)

    # -- verbs -------------------------------------------------------------

    async def select(
        self, table: str, params: dict[str, str] | None = None
    ) -> list[dict[str, Any]]:
        result = await self._request("GET", table, params=params)
        return result if isinstance(result, list) else []

    async def select_one(
        self, table: str, params: dict[str, str] | None = None
    ) -> dict[str, Any] | None:
        rows = await self.select(table, params)
        return rows[0] if rows else None

    async def insert(
        self,
        table: str,
        row: dict[str, Any],
        params: dict[str, str] | None = None,
    ) -> dict[str, Any]:
        result = await self._request(
            "POST",
            table,
            params=params,
            body=row,
            prefer="return=representation",
        )
        if isinstance(result, list) and result:
            return result[0]
        return result if isinstance(result, dict) else {}

    async def insert_many(
        self,
        table: str,
        rows: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        if not rows:
            return []
        result = await self._request(
            "POST",
            table,
            body=rows,
            prefer="return=representation",
        )
        return result if isinstance(result, list) else []

    async def update(
        self,
        table: str,
        params: dict[str, str],
        patch: dict[str, Any],
    ) -> list[dict[str, Any]]:
        result = await self._request(
            "PATCH",
            table,
            params=params,
            body=patch,
            prefer="return=representation",
        )
        return result if isinstance(result, list) else []

    async def rpc(self, function_name: str, args: dict[str, Any]) -> Any:
        """Invoke a Postgres function exposed under /rest/v1/rpc/<function_name>."""
        return await self._request("POST", f"rpc/{function_name}", body=args)

#!/usr/bin/env python
"""Live probe: rider assignment and delivery execution over HTTP, against the hosted DB.

Run from the repo root with the API listening in development mode:

    npm run api:dev            # or: cd apps/api && uvicorn app.main:app --port 8013
    apps/api/.venv/bin/python scripts/probe_rider_flow.py

The probe creates a throwaway rider, a throwaway delivery and walks the whole chain:
vendor lists riders, tries to assign an unconfirmed delivery without a reason (must be
refused), assigns with a reason, the rider reads their own deliveries, reports
picked_up -> in_transit -> arrived -> delivered, and the probe checks that the assignment
closed and the rider is free again. It deletes what it created and prints what it saw.
Secrets are never printed. Exits non-zero on the first broken rule.
"""

from __future__ import annotations

import asyncio
import os
import sys
import uuid
from pathlib import Path
from typing import Any

import httpx

REPO_ROOT = Path(__file__).resolve().parent.parent
API_DIR = REPO_ROOT / "apps" / "api"
sys.path.insert(0, str(API_DIR))
os.chdir(API_DIR)

from app.core.config import get_settings  # noqa: E402

BASE = os.environ.get("API_BASE", "http://127.0.0.1:8013")


def check(condition: bool, message: str) -> None:
    if not condition:
        raise SystemExit(f"FAILED: {message}")
    print(f"ok   {message}")


class RetryingClient:
    """httpx client that retries the flaky part of this sandbox network.

    TLS handshakes to the hosted project time out now and then, which surfaces as a
    transport error or a 503 from the API. A retry is honest here: the probe only reads
    and writes rows it owns, and a 503 means the server did not get to the database.
    """

    def __init__(self, base_url: str, attempts: int = 5) -> None:
        self.client = httpx.AsyncClient(base_url=base_url, timeout=60)
        self.attempts = attempts

    async def _call(self, method: str, path: str, **kwargs: Any) -> httpx.Response:
        last: object = None
        for attempt in range(self.attempts):
            try:
                response = await self.client.request(method, path, **kwargs)
            except httpx.TransportError as error:
                last = error
            else:
                if response.status_code != 503:
                    return response
                last = f"503 {response.text[:120]}"
            await asyncio.sleep(2 * (attempt + 1))
        raise SystemExit(f"gave up on {method} {path} after {self.attempts} attempts: {last}")

    async def get(self, path: str, **kwargs: Any) -> httpx.Response:
        return await self._call("GET", path, **kwargs)

    async def post(self, path: str, **kwargs: Any) -> httpx.Response:
        return await self._call("POST", path, **kwargs)

    async def patch(self, path: str, **kwargs: Any) -> httpx.Response:
        return await self._call("PATCH", path, **kwargs)

    async def aclose(self) -> None:
        await self.client.aclose()


class Rest:
    """The two PostgREST calls the probe needs for setup and cleanup."""

    def __init__(self, url: str, service_key: str) -> None:
        self.url = url.rstrip("/") + "/rest/v1"
        self.headers = {
            "apikey": service_key,
            "Authorization": f"Bearer {service_key}",
            "Content-Type": "application/json",
            "Prefer": "return=representation",
        }
        self.client = httpx.AsyncClient(timeout=30)

    async def insert(self, table: str, row: dict[str, Any]) -> None:
        last: object = None
        for attempt in range(5):
            try:
                response = await self.client.post(
                    f"{self.url}/{table}", json=row, headers=self.headers, timeout=60
                )
            except httpx.TransportError as error:
                last = error
            else:
                if response.status_code < 400:
                    return
                if response.status_code < 500:
                    raise SystemExit(
                        f"setup failed on {table}: {response.status_code} {response.text[:300]}"
                    )
                last = f"{response.status_code} {response.text[:200]}"
            await asyncio.sleep(2 * (attempt + 1))
        raise SystemExit(f"setup on {table} never reached the database: {last}")

    async def delete(self, table: str, query: dict[str, str]) -> None:
        try:
            response = await self.client.delete(
                f"{self.url}/{table}", params=query, headers=self.headers, timeout=60
            )
        except httpx.HTTPError as error:
            print(f"warn cleanup {table}: {error}")
            return
        if response.status_code >= 400:
            print(f"warn cleanup {table}: {response.status_code} {response.text[:200]}")

    async def delete_auth_user(self, user_id: str) -> None:
        """GoTrue deletes are slower than the REST calls, so they get their own timeout."""
        try:
            response = await self.client.delete(
                f"{self.url.rsplit('/rest/v1', 1)[0]}/auth/v1/admin/users/{user_id}",
                headers=self.headers,
                timeout=60,
            )
        except httpx.HTTPError as error:
            print(f"warn cleanup auth user: {error}")
            return
        if response.status_code >= 400:
            print(f"warn cleanup auth user: {response.status_code} {response.text[:200]}")

    async def close(self) -> None:
        await self.client.aclose()


async def main() -> None:
    settings = get_settings()
    if not settings.supabase_url or not settings.supabase_service_role_key:
        raise SystemExit("SUPABASE_URL and the service key must be in apps/api/.env")

    rest = Rest(settings.supabase_url, settings.supabase_service_role_key)
    profile_id = str(uuid.uuid4())
    auth_created = False
    rider_id: str | None = None
    delivery_id: str | None = None
    customer_id: str | None = None

    api = RetryingClient(BASE)
    api_auth = httpx.AsyncClient(base_url=settings.supabase_url.rstrip("/"), timeout=30)
    rider_headers: dict[str, str] = {}

    try:
        # profiles.id points at auth.users, so the throwaway account is made through the
        # GoTrue admin API and its id is the profile id from here on.
        auth = await api_auth.post(
            "/auth/v1/admin/users",
            headers={
                "apikey": settings.supabase_service_role_key or "",
                "Authorization": f"Bearer {settings.supabase_service_role_key}",
            },
            json={
                "email": f"probe-rider-{uuid.uuid4().hex[:8]}@example.com",
                "password": uuid.uuid4().hex + "Aa1!",
                "email_confirm": True,
            },
        )
        if auth.status_code >= 400:
            raise SystemExit(f"could not create the probe auth user: {auth.status_code} {auth.text[:300]}")
        profile_id = str(auth.json()["id"])
        rider_headers["X-Dev-Profile-Id"] = profile_id
        auth_created = True

        await rest.insert(
            "profiles",
            {"id": profile_id, "full_name": "Hermes Rider Probe", "role": "rider"},
        )
        await rest.insert(
            "riders",
            {"profile_id": profile_id, "vehicle_type": "bicycle", "availability_status": "offline"},
        )

        listing = await api.get("/api/v1/riders", params={"availability": "available"})
        check(listing.status_code == 200, "GET /api/v1/riders returns 200 for the vendor")
        probe_row = next(
            (row for row in listing.json()["data"]["items"] if row["profile_id"] == profile_id),
            None,
        )
        check(probe_row is None, "a rider who is offline is not offered for assignment")
        if probe_row is not None:
            rider_id = probe_row["id"]

        rider = await api.get("/api/v1/riders/me", headers=rider_headers)
        check(
            rider.status_code == 200,
            f"the rider reads their own row with the dev bypass ({rider.status_code} {rider.text[:200]})",
        )
        rider_id = rider.json()["data"]["id"]

        online = await api.patch(
            "/api/v1/riders/me",
            headers=rider_headers,
            json={"availability_status": "available"},
        )
        check(
            online.status_code == 200,
            f"the rider goes available ({online.status_code} {online.text[:300]})",
        )

        listing = await api.get("/api/v1/riders", params={"availability": "available"})
        names = [row["full_name"] for row in listing.json()["data"]["items"]]
        check("Hermes Rider Probe" in names, "the available rider now appears in the vendor list")

        created = await api.post(
            "/api/v1/deliveries",
            json={
                "customer": {"full_name": "Probe Customer", "preferred_language": "en"},
                "address": {"original_description": "behind Total filling station, Tanke"},
                "order_reference": "PROBE-RIDER",
            },
        )
        check(created.status_code == 201, "vendor creates a delivery")
        delivery_id = created.json()["data"]["id"]
        customer_id = created.json()["data"]["customer"]["id"]
        print(f"     delivery {delivery_id} reference {created.json()['data']['reference']}")

        refused = await api.post(
            f"/api/v1/deliveries/{delivery_id}/assign-rider",
            json={"rider_id": rider_id},
        )
        check(refused.status_code == 409, "assigning an unconfirmed delivery with no reason is refused")
        check(
            "override_reason" in refused.json()["message"],
            "the refusal names override_reason",
        )

        assigned = await api.post(
            f"/api/v1/deliveries/{delivery_id}/assign-rider",
            json={
                "rider_id": rider_id,
                "override_reason": "probe: customer confirmed by phone, vendor override",
                "notes": "probe assignment",
            },
        )
        check(assigned.status_code == 201, "assigning with a written override reason is accepted")
        assignment_id = assigned.json()["data"]["id"]
        print(f"     assignment {assignment_id} status {assigned.json()['data']['status']}")

        busy = await api.get("/api/v1/riders/me", headers=rider_headers)
        check(busy.json()["data"]["availability_status"] == "busy", "the assigned rider is busy")

        locked = await api.patch(
            "/api/v1/riders/me", headers=rider_headers, json={"availability_status": "offline"}
        )
        check(locked.status_code == 409, "a rider holding a delivery cannot go offline")

        mine = await api.get("/api/v1/riders/me/deliveries", headers=rider_headers)
        items = mine.json()["data"]["items"]
        check(mine.status_code == 200 and len(items) == 1, "the rider sees exactly one delivery")
        item = items[0]
        check(item["confirmed_destination"] is None, "an unconfirmed address has no destination block")
        check(
            item["original_description"] == "behind Total filling station, Tanke",
            "the original words come back verbatim",
        )

        other = await api.get(
            f"/api/v1/riders/me/deliveries/{delivery_id}",
            headers={"X-Dev-Profile-Id": settings.dev_vendor_profile_id or ""},
        )
        check(other.status_code in (403, 404), "another account cannot read the rider's delivery")

        for status in ("picked_up", "in_transit", "arrived", "delivered"):
            step = await api.post(
                f"/api/v1/riders/me/deliveries/{delivery_id}/status",
                headers=rider_headers,
                json={"status": status},
            )
            check(step.status_code == 200, f"the rider reports {status}")
            check(step.json()["data"]["status"] == status, f"delivery status is now {status}")

        free = await api.get("/api/v1/riders/me", headers=rider_headers)
        check(
            free.json()["data"]["availability_status"] == "available",
            "the rider is available again after delivering",
        )
        drained = await api.get("/api/v1/riders/me/deliveries", headers=rider_headers)
        check(drained.json()["data"]["items"] == [], "the delivered job is no longer in the queue")

        history = await api.get(f"/api/v1/deliveries/{delivery_id}/rider-assignments")
        rows = history.json()["data"]["items"]
        check(history.status_code == 200 and len(rows) == 1, "the vendor sees one assignment row")
        check(rows[0]["status"] == "unassigned", "the assignment closed on delivery")
        check(rows[0]["ended_at"] is not None, "the closed assignment has an ended_at")
        check(rows[0]["rider_name"] == "Hermes Rider Probe", "the history carries the rider name")
    finally:
        if delivery_id:
            await rest.delete("deliveries", {"id": f"eq.{delivery_id}"})
        if customer_id:
            await rest.delete("customers", {"id": f"eq.{customer_id}"})
        if rider_id:
            await rest.delete("riders", {"id": f"eq.{rider_id}"})
        await rest.delete("profiles", {"id": f"eq.{profile_id}"})
        if auth_created:
            await rest.delete_auth_user(profile_id)
        await rest.close()
        await api.aclose()
        await api_auth.aclose()

    print("probe finished: every rider rule held against the hosted database")


if __name__ == "__main__":
    asyncio.run(main())

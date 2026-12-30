"""Tests for /api/v1/admin/* endpoints and role enforcement."""

from __future__ import annotations

from typing import Any
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.api.deps import Actor, get_current_actor, get_repository
from app.main import app

ADMIN_ID = str(uuid4())
VENDOR_ID = str(uuid4())
VENDOR_PROFILE_ID = str(uuid4())
RIDER_ID = str(uuid4())
RIDER_PROFILE_ID = str(uuid4())
DELIVERY_ID = str(uuid4())


class FakeAdminRepo:
    def __init__(self) -> None:
        self.vendors: dict[str, dict[str, Any]] = {
            VENDOR_ID: {
                "id": VENDOR_ID,
                "profile_id": VENDOR_PROFILE_ID,
                "business_name": "Tanke Fresh",
                "business_phone": "+2348030000001",
                "business_email": "orders@tankefresh.ng",
                "default_language": "en",
                "is_active": True,
                "profiles": {"full_name": "Amina Lawal"},
                "created_at": "2026-12-30T09:00:00+00:00",
            }
        }
        self.riders: list[dict[str, Any]] = [
            {
                "id": RIDER_ID,
                "profile_id": RIDER_PROFILE_ID,
                "vehicle_type": "Motorcycle",
                "vehicle_registration": "KWL 123 AB",
                "availability_status": "available",
                "is_active": True,
                "profiles": {"full_name": "Musa Ibrahim", "phone_number": "+2348030000002"},
                "created_at": "2026-12-30T09:10:00+00:00",
            }
        ]
        self.deliveries: list[dict[str, Any]] = [
            {
                "id": DELIVERY_ID,
                "reference": "WAMI-2026-00001",
                "status": "address_confirmed",
                "vendor_id": VENDOR_ID,
                "created_at": "2026-12-30T09:20:00+00:00",
                "addresses": {"verification_status": "confirmed"},
            }
        ]
        self.audit: list[dict[str, Any]] = [
            {
                "id": str(uuid4()),
                "actor_id": VENDOR_PROFILE_ID,
                "actor_role": "vendor",
                "action": "delivery.created",
                "entity_type": "deliveries",
                "entity_id": DELIVERY_ID,
                "metadata": {},
                "created_at": "2026-12-30T09:20:00+00:00",
            }
        ]

    async def list_all_vendors(
        self, *, limit: int = 50, offset: int = 0
    ) -> list[dict[str, Any]]:
        return list(self.vendors.values())

    async def get_vendor(self, vendor_id: str) -> dict[str, Any] | None:
        return self.vendors.get(vendor_id)

    async def update_vendor(
        self, vendor_id: str, patch: dict[str, Any]
    ) -> list[dict[str, Any]]:
        self.vendors[vendor_id] = {**self.vendors[vendor_id], **patch}
        return [self.vendors[vendor_id]]

    async def list_riders(
        self, *, availability: str | None = None, limit: int = 50, offset: int = 0
    ) -> list[dict[str, Any]]:
        return self.riders

    async def list_all_deliveries(
        self, *, limit: int = 100, offset: int = 0
    ) -> list[dict[str, Any]]:
        return self.deliveries

    async def list_audit_logs(
        self, *, action: str | None = None, limit: int = 50, offset: int = 0
    ) -> list[dict[str, Any]]:
        return self.audit

    async def list_failed_calls(
        self, *, limit: int = 50, offset: int = 0
    ) -> list[dict[str, Any]]:
        return []

    async def append_audit(self, event: Any) -> None:
        self.audit.append(
            {
                "id": str(uuid4()),
                "actor_id": event.actor_id,
                "actor_role": event.actor_role,
                "action": event.action,
                "entity_type": event.entity_type,
                "entity_id": event.entity_id,
                "metadata": event.metadata,
                "created_at": "2026-12-30T10:00:00+00:00",
            }
        )


def _client(repo: FakeAdminRepo, *, role: str = "admin") -> TestClient:
    app.dependency_overrides[get_repository] = lambda: repo
    app.dependency_overrides[get_current_actor] = lambda: Actor(
        profile={"id": ADMIN_ID, "role": role, "is_active": True},
        vendor=None,
        rider=None,
        identity_source="access_token",
    )
    return TestClient(app)


@pytest.fixture(autouse=True)
def _clear_overrides() -> Any:
    yield
    app.dependency_overrides.clear()


def test_non_admin_is_rejected_with_403() -> None:
    repo = FakeAdminRepo()
    client = _client(repo, role="vendor")
    assert client.get("/api/v1/admin/overview").status_code == 403
    patch_res = client.patch(
        f"/api/v1/admin/vendors/{VENDOR_ID}/status", json={"is_active": False}
    )
    assert patch_res.status_code == 403


def test_admin_overview_vendor_toggle_and_audit_logs() -> None:
    repo = FakeAdminRepo()
    client = _client(repo, role="admin")

    overview = client.get("/api/v1/admin/overview")
    assert overview.status_code == 200
    assert overview.json()["data"]["total_vendors"] == 1
    assert overview.json()["data"]["confirmed_deliveries"] == 1

    suspended = client.patch(
        f"/api/v1/admin/vendors/{VENDOR_ID}/status", json={"is_active": False}
    )
    assert suspended.status_code == 200
    assert suspended.json()["data"]["is_active"] is False

    logs = client.get("/api/v1/admin/audit-logs")
    assert logs.status_code == 200
    assert any(item["action"] == "vendor.status_changed" for item in logs.json()["data"]["items"])

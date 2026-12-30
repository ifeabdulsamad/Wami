"""Tests for PATCH /deliveries/{id} and POST /deliveries/{id}/cancel."""

from __future__ import annotations

from typing import Any
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.api.deps import VendorContext, get_current_vendor, get_repository
from app.main import app

VENDOR_ID = str(uuid4())
PROFILE_ID = str(uuid4())
OTHER_VENDOR_ID = str(uuid4())
DELIVERY_ID = str(uuid4())
RIDER_ID = str(uuid4())
ASSIGNMENT_ID = str(uuid4())


class FakeDeliveryRepo:
    def __init__(self, status: str = "assigned") -> None:
        self.deliveries: dict[str, dict[str, Any]] = {
            DELIVERY_ID: {
                "id": DELIVERY_ID,
                "reference": "WAMI-2026-00010",
                "vendor_id": VENDOR_ID,
                "status": status,
                "order_reference": "ORD-100",
                "delivery_notes": "Call on arrival",
                "rider_id": RIDER_ID if status == "assigned" else None,
                "created_at": "2026-12-30T10:00:00+00:00",
                "customers": {
                    "id": str(uuid4()),
                    "full_name": "Kemi Adeyemi",
                    "preferred_language": "en",
                },
                "addresses": {
                    "id": str(uuid4()),
                    "original_description": "Opposite Tanke market",
                    "verification_status": "confirmed",
                    "latitude": 8.4848,
                    "longitude": 4.5933,
                },
            }
        }
        self.assignments: dict[str, dict[str, Any]] = (
            {
                ASSIGNMENT_ID: {
                    "id": ASSIGNMENT_ID,
                    "delivery_id": DELIVERY_ID,
                    "rider_id": RIDER_ID,
                    "status": "active",
                    "ended_at": None,
                }
            }
            if status == "assigned"
            else {}
        )
        self.riders: dict[str, dict[str, Any]] = {
            RIDER_ID: {
                "id": RIDER_ID,
                "availability_status": "busy" if status == "assigned" else "available",
            }
        }
        self.audit: list[Any] = []

    async def get_delivery(self, delivery_id: str) -> dict[str, Any] | None:
        return self.deliveries.get(delivery_id)

    async def update_delivery(
        self, delivery_id: str, patch: dict[str, Any]
    ) -> list[dict[str, Any]]:
        self.deliveries[delivery_id] = {**self.deliveries[delivery_id], **patch}
        return [self.deliveries[delivery_id]]

    async def get_active_assignment(self, delivery_id: str) -> dict[str, Any] | None:
        for row in self.assignments.values():
            if row["delivery_id"] == delivery_id and row["status"] == "active":
                return row
        return None

    async def update_assignment(
        self, assignment_id: str, patch: dict[str, Any]
    ) -> list[dict[str, Any]]:
        self.assignments[assignment_id] = {**self.assignments[assignment_id], **patch}
        return [self.assignments[assignment_id]]

    async def update_rider(self, rider_id: str, patch: dict[str, Any]) -> list[dict[str, Any]]:
        self.riders[rider_id] = {**self.riders[rider_id], **patch}
        return [self.riders[rider_id]]

    async def append_audit(self, event: Any) -> None:
        self.audit.append(event)


def _client(repo: FakeDeliveryRepo) -> TestClient:
    app.dependency_overrides[get_repository] = lambda: repo
    app.dependency_overrides[get_current_vendor] = lambda: VendorContext(
        profile={"id": PROFILE_ID, "role": "vendor"},
        vendor={"id": VENDOR_ID},
        identity_source="access_token",
    )
    return TestClient(app)


@pytest.fixture(autouse=True)
def _clear_overrides() -> Any:
    yield
    app.dependency_overrides.clear()


def test_patch_delivery_updates_notes_and_order_reference() -> None:
    repo = FakeDeliveryRepo(status="awaiting_address")
    client = _client(repo)

    res = client.patch(
        f"/api/v1/deliveries/{DELIVERY_ID}",
        json={"order_reference": "ORD-202", "delivery_notes": "Gate is green"},
    )

    assert res.status_code == 200
    data = res.json()["data"]
    assert data["order_reference"] == "ORD-202"
    assert data["delivery_notes"] == "Gate is green"
    assert repo.audit[-1].action == "delivery.updated"


def test_cancel_assigned_delivery_frees_rider_and_closes_assignment() -> None:
    repo = FakeDeliveryRepo(status="assigned")
    client = _client(repo)

    res = client.post(
        f"/api/v1/deliveries/{DELIVERY_ID}/cancel",
        json={"reason": "Customer rescheduled"},
    )

    assert res.status_code == 200
    assert res.json()["data"]["status"] == "cancelled"
    assert repo.assignments[ASSIGNMENT_ID]["status"] == "unassigned"
    assert repo.assignments[ASSIGNMENT_ID]["ended_at"] is not None
    assert repo.riders[RIDER_ID]["availability_status"] == "available"
    assert repo.deliveries[DELIVERY_ID]["rider_id"] is None
    assert repo.audit[-1].action == "delivery.cancelled"


def test_cannot_cancel_or_edit_picked_up_or_cancelled_delivery() -> None:
    picked_up = _client(FakeDeliveryRepo(status="picked_up"))
    assert picked_up.post(f"/api/v1/deliveries/{DELIVERY_ID}/cancel").status_code == 409

    cancelled = _client(FakeDeliveryRepo(status="cancelled"))
    patch_res = cancelled.patch(
        f"/api/v1/deliveries/{DELIVERY_ID}", json={"delivery_notes": "x"}
    )
    assert patch_res.status_code == 409


def test_other_vendor_delivery_is_404() -> None:
    repo = FakeDeliveryRepo(status="awaiting_address")
    repo.deliveries[DELIVERY_ID]["vendor_id"] = OTHER_VENDOR_ID
    client = _client(repo)

    assert (
        client.patch(f"/api/v1/deliveries/{DELIVERY_ID}", json={"delivery_notes": "x"}).status_code
        == 404
    )
    assert client.post(f"/api/v1/deliveries/{DELIVERY_ID}/cancel").status_code == 404

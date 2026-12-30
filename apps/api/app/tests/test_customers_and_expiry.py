"""Tests for vendor-scoped Customers CRUD and ADR-008 D-4 coordinate expiry."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.api.deps import (
    RiderContext,
    VendorContext,
    get_current_rider,
    get_current_vendor,
    get_repository,
)
from app.domain.verification import are_coords_expired
from app.main import app

VENDOR_ID = str(uuid4())
OTHER_VENDOR_ID = str(uuid4())
PROFILE_ID = str(uuid4())
CUSTOMER_ID = str(uuid4())
RIDER_ID = str(uuid4())
RIDER_PROFILE_ID = str(uuid4())
DELIVERY_ID = str(uuid4())


class FakeCustomerAndExpiryRepo:
    def __init__(self, *, expired: bool = False) -> None:
        self.customers: dict[str, dict[str, Any]] = {}
        self.audit: list[Any] = []
        expiry = (
            (datetime.now(UTC) - timedelta(days=1)).isoformat()
            if expired
            else (datetime.now(UTC) + timedelta(days=10)).isoformat()
        )
        self.delivery: dict[str, Any] = {
            "id": DELIVERY_ID,
            "reference": "WAMI-2026-00050",
            "vendor_id": VENDOR_ID,
            "status": "assigned",
            "order_reference": None,
            "delivery_notes": None,
            "created_at": "2026-12-30T09:00:00+00:00",
            "customers": {
                "id": CUSTOMER_ID,
                "full_name": "Sadiq Umar",
                "phone_number": "+2348030000099",
                "preferred_language": "ha",
            },
            "addresses": {
                "id": str(uuid4()),
                "original_description": "Near Fate roundabout",
                "formatted_address": "Fate Roundabout, Ilorin",
                "neighbourhood": "Fate",
                "verification_status": "confirmed",
                "source": "geocoder",
                "latitude": 8.491,
                "longitude": 4.581,
                "precision_type": "street",
                "coords_expires_at": expiry,
            },
        }

    async def create_customer(
        self,
        *,
        vendor_id: str,
        full_name: str,
        phone_number: str | None,
        preferred_language: str = "en",
    ) -> dict[str, Any]:
        cid = str(uuid4())
        row = {
            "id": cid,
            "vendor_id": vendor_id,
            "full_name": full_name,
            "phone_number": phone_number,
            "preferred_language": preferred_language,
            "created_at": "2026-12-30T09:00:00+00:00",
        }
        self.customers[cid] = row
        return row

    async def get_customer(self, customer_id: str) -> dict[str, Any] | None:
        return self.customers.get(customer_id)

    async def list_customers(
        self, vendor_id: str, *, limit: int = 50, offset: int = 0
    ) -> list[dict[str, Any]]:
        return [c for c in self.customers.values() if c["vendor_id"] == vendor_id]

    async def update_customer(
        self, customer_id: str, patch: dict[str, Any]
    ) -> list[dict[str, Any]]:
        self.customers[customer_id] = {**self.customers[customer_id], **patch}
        return [self.customers[customer_id]]

    async def list_rider_assignments(
        self, rider_id: str, *, status: str | None = "active"
    ) -> list[dict[str, Any]]:
        return [
            {
                "id": str(uuid4()),
                "delivery_id": DELIVERY_ID,
                "rider_id": rider_id,
                "status": "active",
                "assigned_at": "2026-12-30T09:05:00+00:00",
                "notes": None,
                "deliveries": self.delivery,
            }
        ]

    async def get_delivery(self, delivery_id: str) -> dict[str, Any] | None:
        return self.delivery if delivery_id == DELIVERY_ID else None

    async def append_audit(self, event: Any) -> None:
        self.audit.append(event)


def _client(repo: FakeCustomerAndExpiryRepo) -> TestClient:
    app.dependency_overrides[get_repository] = lambda: repo
    app.dependency_overrides[get_current_vendor] = lambda: VendorContext(
        profile={"id": PROFILE_ID, "role": "vendor"},
        vendor={"id": VENDOR_ID},
        identity_source="access_token",
    )
    app.dependency_overrides[get_current_rider] = lambda: RiderContext(
        profile={"id": RIDER_PROFILE_ID, "role": "rider"},
        rider={"id": RIDER_ID, "profile_id": RIDER_PROFILE_ID},
        identity_source="access_token",
    )
    return TestClient(app)


@pytest.fixture(autouse=True)
def _clear_overrides() -> Any:
    yield
    app.dependency_overrides.clear()


def test_customer_crud_and_tenant_isolation() -> None:
    repo = FakeCustomerAndExpiryRepo()
    client = _client(repo)

    created = client.post(
        "/api/v1/customers",
        json={
            "full_name": "Bola Ahmed",
            "phone_number": "+2348031112222",
            "preferred_language": "yo",
        },
    )
    assert created.status_code == 201
    cid = created.json()["data"]["id"]

    listed = client.get("/api/v1/customers")
    assert listed.status_code == 200
    assert [c["id"] for c in listed.json()["data"]["items"]] == [cid]

    updated = client.patch(f"/api/v1/customers/{cid}", json={"preferred_language": "pcm"})
    assert updated.status_code == 200
    assert updated.json()["data"]["preferred_language"] == "pcm"

    other_id = str(uuid4())
    repo.customers[other_id] = {
        "id": other_id,
        "vendor_id": OTHER_VENDOR_ID,
        "full_name": "Other",
        "phone_number": None,
        "preferred_language": "en",
        "created_at": "2026-12-30T09:00:00+00:00",
    }
    assert client.get(f"/api/v1/customers/{other_id}").status_code == 404
    assert client.patch(f"/api/v1/customers/{other_id}", json={"full_name": "X"}).status_code == 404


def test_expired_coords_are_withheld_from_rider_and_vendor_summary() -> None:
    gps_addr = {"source": "customer_gps", "coords_expires_at": "2020-01-01T00:00:00Z"}
    geo_addr = {"source": "geocoder", "coords_expires_at": "2020-01-01T00:00:00Z"}
    assert are_coords_expired(gps_addr) is False
    assert are_coords_expired(geo_addr) is True

    expired_client = _client(FakeCustomerAndExpiryRepo(expired=True))
    rider_res = expired_client.get(f"/api/v1/riders/me/deliveries/{DELIVERY_ID}")
    assert rider_res.status_code == 200
    assert rider_res.json()["data"]["confirmed_destination"] is None

    vendor_res = expired_client.get(f"/api/v1/deliveries/{DELIVERY_ID}")
    assert vendor_res.status_code == 200
    addr = vendor_res.json()["data"]["address"]
    assert addr["verification_status"] == "needs_review"
    assert addr["latitude"] is None
    assert addr["longitude"] is None

    fresh_client = _client(FakeCustomerAndExpiryRepo(expired=False))
    fresh_rider = fresh_client.get(f"/api/v1/riders/me/deliveries/{DELIVERY_ID}")
    assert fresh_rider.json()["data"]["confirmed_destination"]["latitude"] == 8.491

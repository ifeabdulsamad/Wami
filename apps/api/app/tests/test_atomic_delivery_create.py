"""Tests for atomic delivery creation via create_delivery_bundle RPC."""

from __future__ import annotations

from typing import Any
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.api.deps import VendorContext, get_current_vendor, get_repository
from app.main import app

VENDOR_ID = str(uuid4())
PROFILE_ID = str(uuid4())


class FakeAtomicDeliveryRepo:
    def __init__(self) -> None:
        self.calls: list[dict[str, Any]] = []
        self.deliveries: dict[str, dict[str, Any]] = {}
        self.audit: list[Any] = []

    async def create_delivery_bundle(
        self,
        *,
        vendor_id: str,
        customer_full_name: str,
        customer_phone_number: str | None,
        customer_preferred_language: str,
        original_description: str,
        order_reference: str | None = None,
        delivery_notes: str | None = None,
    ) -> dict[str, Any]:
        self.calls.append(
            {
                "vendor_id": vendor_id,
                "customer_full_name": customer_full_name,
                "customer_phone_number": customer_phone_number,
                "customer_preferred_language": customer_preferred_language,
                "original_description": original_description,
                "order_reference": order_reference,
                "delivery_notes": delivery_notes,
            }
        )
        delivery_id = str(uuid4())
        customer_id = str(uuid4())
        address_id = str(uuid4())
        self.deliveries[delivery_id] = {
            "id": delivery_id,
            "reference": "WAMI-2026-00099",
            "status": "awaiting_address",
            "vendor_id": vendor_id,
            "order_reference": order_reference,
            "delivery_notes": delivery_notes,
            "created_at": "2026-12-30T11:30:00+00:00",
            "customers": {
                "id": customer_id,
                "full_name": customer_full_name,
                "preferred_language": customer_preferred_language,
            },
            "addresses": {
                "id": address_id,
                "original_description": original_description,
                "verification_status": "pending",
                "latitude": None,
                "longitude": None,
            },
        }
        return {
            "id": delivery_id,
            "reference": "WAMI-2026-00099",
            "status": "awaiting_address",
            "customer_id": customer_id,
            "address_id": address_id,
            "created_at": "2026-12-30T11:30:00+00:00",
        }

    async def get_delivery(self, delivery_id: str) -> dict[str, Any] | None:
        return self.deliveries.get(delivery_id)

    async def append_audit(self, event: Any) -> None:
        self.audit.append(event)


@pytest.fixture(autouse=True)
def _clear_overrides() -> Any:
    yield
    app.dependency_overrides.clear()


def test_create_delivery_uses_atomic_bundle_rpc() -> None:
    repo = FakeAtomicDeliveryRepo()
    app.dependency_overrides[get_repository] = lambda: repo
    app.dependency_overrides[get_current_vendor] = lambda: VendorContext(
        profile={"id": PROFILE_ID, "role": "vendor"},
        vendor={"id": VENDOR_ID},
        identity_source="access_token",
    )
    client = TestClient(app)

    res = client.post(
        "/api/v1/deliveries",
        json={
            "customer": {
                "full_name": "Kemi Adeyemi",
                "phone_number": "+2348030001111",
                "preferred_language": "yo",
            },
            "address": {"original_description": "Opposite Tanke market"},
            "order_reference": "ORD-901",
            "delivery_notes": "Call at gate",
        },
    )

    assert res.status_code == 201
    assert len(repo.calls) == 1
    assert repo.calls[0]["vendor_id"] == VENDOR_ID
    assert repo.calls[0]["original_description"] == "Opposite Tanke market"
    assert res.json()["data"]["reference"] == "WAMI-2026-00099"
    assert repo.audit[-1].action == "delivery.created"

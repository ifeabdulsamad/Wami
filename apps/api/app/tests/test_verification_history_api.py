"""Tests for GET /api/v1/verification/history and POST /sessions/{id}/escalate."""

from __future__ import annotations

from typing import Any
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.api.deps import VendorContext, get_current_vendor, get_repository
from app.main import app

VENDOR_ID = str(uuid4())
OTHER_VENDOR_ID = str(uuid4())
PROFILE_ID = str(uuid4())
DELIVERY_ID = str(uuid4())
ADDRESS_ID = str(uuid4())
SESSION_ID = str(uuid4())


class FakeVerificationHistoryRepo:
    def __init__(self, *, confirmed: bool = False, other_vendor: bool = False) -> None:
        self.session: dict[str, Any] = {
            "id": SESSION_ID,
            "delivery_id": DELIVERY_ID,
            "address_id": ADDRESS_ID,
            "session_status": "confirmed" if confirmed else "collecting_information",
            "verification_method": "web",
            "token_prefix": "AbCd1234",
            "customer_confirmed": confirmed,
            "confirmed_by_channel": "web" if confirmed else None,
            "confirmed_at": "2026-12-30T10:15:00+00:00" if confirmed else None,
            "expires_at": "2026-12-31T10:00:00+00:00",
            "revoked_at": None,
            "created_at": "2026-12-30T10:00:00+00:00",
        }
        self.delivery: dict[str, Any] = {
            "id": DELIVERY_ID,
            "reference": "WAMI-2026-00015",
            "vendor_id": OTHER_VENDOR_ID if other_vendor else VENDOR_ID,
            "status": "address_confirmed" if confirmed else "awaiting_address",
            "customers": {"full_name": "Tunde Bakare"},
            "addresses": {
                "id": ADDRESS_ID,
                "original_description": "Behind Challenge bookshop",
                "verification_status": "confirmed" if confirmed else "in_progress",
            },
        }
        self.audit: list[Any] = []

    async def list_verification_sessions_for_vendor(
        self,
        vendor_id: str,
        *,
        session_status: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[dict[str, Any]]:
        if self.delivery["vendor_id"] != vendor_id:
            return []
        if session_status and self.session["session_status"] != session_status:
            return []
        return [{**self.session, "deliveries": self.delivery}]

    async def get_session(self, session_id: str) -> dict[str, Any] | None:
        return self.session if session_id == SESSION_ID else None

    async def get_delivery(self, delivery_id: str) -> dict[str, Any] | None:
        return self.delivery if delivery_id == DELIVERY_ID else None

    async def update_session(
        self, session_id: str, patch: dict[str, Any]
    ) -> list[dict[str, Any]]:
        self.session = {**self.session, **patch}
        return [self.session]

    async def update_address(
        self, address_id: str, patch: dict[str, Any]
    ) -> list[dict[str, Any]]:
        self.delivery["addresses"] = {**self.delivery["addresses"], **patch}
        return [self.delivery["addresses"]]

    async def append_audit(self, event: Any) -> None:
        self.audit.append(event)


def _client(repo: FakeVerificationHistoryRepo) -> TestClient:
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


def test_list_verification_history_returns_vendor_sessions() -> None:
    repo = FakeVerificationHistoryRepo()
    client = _client(repo)

    res = client.get("/api/v1/verification/history")

    assert res.status_code == 200
    items = res.json()["data"]["items"]
    assert len(items) == 1
    assert items[0]["delivery_reference"] == "WAMI-2026-00015"
    assert items[0]["token_prefix"] == "AbCd1234"
    assert "token_hash" not in items[0]


def test_escalate_session_moves_address_to_needs_review() -> None:
    repo = FakeVerificationHistoryRepo()
    client = _client(repo)

    res = client.post(f"/api/v1/verification/sessions/{SESSION_ID}/escalate")

    assert res.status_code == 200
    assert res.json()["data"]["session_status"] == "escalated"
    assert res.json()["data"]["verification_status"] == "needs_review"
    assert repo.audit[-1].action == "verification_session.escalated"


def test_cannot_escalate_confirmed_or_other_vendor_session() -> None:
    confirmed_client = _client(FakeVerificationHistoryRepo(confirmed=True))
    assert (
        confirmed_client.post(f"/api/v1/verification/sessions/{SESSION_ID}/escalate").status_code
        == 409
    )

    other_client = _client(FakeVerificationHistoryRepo(other_vendor=True))
    assert (
        other_client.post(f"/api/v1/verification/sessions/{SESSION_ID}/escalate").status_code
        == 404
    )

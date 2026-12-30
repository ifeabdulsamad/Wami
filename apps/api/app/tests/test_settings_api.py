"""Tests for profile and vendor self-service settings endpoints."""

from __future__ import annotations

from typing import Any
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.api.deps import Actor, VendorContext, get_current_actor, get_current_vendor, get_repository
from app.main import app

PROFILE_ID = str(uuid4())
VENDOR_ID = str(uuid4())


class FakeSettingsRepo:
    def __init__(self) -> None:
        self.profile: dict[str, Any] = {
            "id": PROFILE_ID,
            "full_name": "Amina Lawal",
            "email": "amina@example.ng",
            "phone_number": "+2348030000001",
            "role": "vendor",
            "preferred_language": "en",
            "is_active": True,
        }
        self.vendor: dict[str, Any] = {
            "id": VENDOR_ID,
            "profile_id": PROFILE_ID,
            "business_name": "Tanke Fresh",
            "business_phone": "+2348030000002",
            "business_email": "orders@tankefresh.ng",
            "business_address": "Tanke Junction, Ilorin",
            "default_language": "en",
            "is_active": True,
        }
        self.audit: list[Any] = []

    async def update_profile(self, profile_id: str, patch: dict[str, Any]) -> list[dict[str, Any]]:
        assert profile_id == PROFILE_ID
        self.profile = {**self.profile, **patch}
        return [self.profile]

    async def update_vendor(self, vendor_id: str, patch: dict[str, Any]) -> list[dict[str, Any]]:
        assert vendor_id == VENDOR_ID
        self.vendor = {**self.vendor, **patch}
        return [self.vendor]

    async def append_audit(self, event: Any) -> None:
        self.audit.append(event)


def _client(repo: FakeSettingsRepo) -> TestClient:
    app.dependency_overrides[get_repository] = lambda: repo
    app.dependency_overrides[get_current_actor] = lambda: Actor(
        profile=repo.profile,
        vendor=repo.vendor,
        rider=None,
        identity_source="access_token",
    )
    app.dependency_overrides[get_current_vendor] = lambda: VendorContext(
        profile=repo.profile,
        vendor=repo.vendor,
        identity_source="access_token",
    )
    return TestClient(app)


@pytest.fixture(autouse=True)
def _clear_overrides() -> Any:
    yield
    app.dependency_overrides.clear()


def test_patch_profile_updates_allowed_fields_and_audits() -> None:
    repo = FakeSettingsRepo()
    client = _client(repo)

    res = client.patch(
        "/api/v1/profiles/me",
        json={"full_name": "Amina Bello", "preferred_language": "yo", "role": "admin"},
    )

    assert res.status_code == 200
    data = res.json()["data"]
    assert data["full_name"] == "Amina Bello"
    assert data["preferred_language"] == "yo"
    assert data["role"] == "vendor"
    assert repo.audit[-1].action == "profile.updated"


def test_get_and_patch_vendor_me() -> None:
    repo = FakeSettingsRepo()
    client = _client(repo)

    fetched = client.get("/api/v1/vendors/me")
    assert fetched.status_code == 200
    assert fetched.json()["data"]["business_name"] == "Tanke Fresh"

    updated = client.patch(
        "/api/v1/vendors/me",
        json={"business_name": "Tanke Mart", "default_language": "pcm"},
    )
    assert updated.status_code == 200
    assert updated.json()["data"]["business_name"] == "Tanke Mart"
    assert updated.json()["data"]["default_language"] == "pcm"
    assert repo.audit[-1].action == "vendor.updated"


def test_empty_patch_payload_is_rejected() -> None:
    repo = FakeSettingsRepo()
    client = _client(repo)

    assert client.patch("/api/v1/profiles/me", json={}).status_code == 400
    assert client.patch("/api/v1/vendors/me", json={}).status_code == 400

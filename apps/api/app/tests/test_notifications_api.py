"""Tests for GET /api/v1/notifications and PATCH /api/v1/notifications/{id}/read."""

from __future__ import annotations

from typing import Any
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.api.deps import Actor, get_current_actor, get_repository
from app.main import app

PROFILE_ID = str(uuid4())
OTHER_PROFILE_ID = str(uuid4())
NOTIF_ID = str(uuid4())
OTHER_NOTIF_ID = str(uuid4())
DELIVERY_ID = str(uuid4())


class FakeNotificationsRepo:
    def __init__(self) -> None:
        self.rows: dict[str, dict[str, Any]] = {
            NOTIF_ID: {
                "id": NOTIF_ID,
                "profile_id": PROFILE_ID,
                "delivery_id": DELIVERY_ID,
                "title": "New delivery assigned",
                "message": "WAMI-2026-00021 is ready for pickup.",
                "notification_type": "rider_assigned",
                "is_read": False,
                "created_at": "2026-12-30T10:00:00+00:00",
            },
            OTHER_NOTIF_ID: {
                "id": OTHER_NOTIF_ID,
                "profile_id": OTHER_PROFILE_ID,
                "delivery_id": DELIVERY_ID,
                "title": "Other user",
                "message": "Private",
                "notification_type": "rider_assigned",
                "is_read": False,
                "created_at": "2026-12-30T10:01:00+00:00",
            },
        }

    async def list_notifications(
        self,
        profile_id: str,
        *,
        unread_only: bool = False,
        limit: int = 50,
        offset: int = 0,
    ) -> list[dict[str, Any]]:
        return [
            row
            for row in self.rows.values()
            if row["profile_id"] == profile_id and (not unread_only or not row["is_read"])
        ]

    async def get_notification(self, notification_id: str) -> dict[str, Any] | None:
        return self.rows.get(notification_id)

    async def mark_notification_read(self, notification_id: str) -> list[dict[str, Any]]:
        self.rows[notification_id] = {**self.rows[notification_id], "is_read": True}
        return [self.rows[notification_id]]


def _client(repo: FakeNotificationsRepo) -> TestClient:
    app.dependency_overrides[get_repository] = lambda: repo
    app.dependency_overrides[get_current_actor] = lambda: Actor(
        profile={"id": PROFILE_ID, "role": "rider"},
        vendor=None,
        rider=None,
        identity_source="access_token",
    )
    return TestClient(app)


@pytest.fixture(autouse=True)
def _clear_overrides() -> Any:
    yield
    app.dependency_overrides.clear()


def test_list_and_mark_notification_read_is_scoped_to_caller() -> None:
    repo = FakeNotificationsRepo()
    client = _client(repo)

    res = client.get("/api/v1/notifications")
    assert res.status_code == 200
    data = res.json()["data"]
    assert len(data["items"]) == 1
    assert data["unread_count"] == 1
    assert data["items"][0]["id"] == NOTIF_ID

    marked = client.patch(f"/api/v1/notifications/{NOTIF_ID}/read")
    assert marked.status_code == 200
    assert marked.json()["data"]["is_read"] is True

    unread = client.get("/api/v1/notifications?unread_only=true")
    assert unread.status_code == 200
    assert unread.json()["data"]["items"] == []

    other = client.patch(f"/api/v1/notifications/{OTHER_NOTIF_ID}/read")
    assert other.status_code == 404

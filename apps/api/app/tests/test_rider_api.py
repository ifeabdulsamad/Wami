"""Rider endpoints over HTTP, with no network and no database (T-015).

The repository is an in-memory double that embeds rows the way PostgREST does, and each
test overrides only the dependency under test. The assertions are about the rules the
routes must keep: who may assign, what a rider may change, which delivery a rider can
see, and what is left in the tables afterwards.
"""

from __future__ import annotations

from typing import Any
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.api.deps import (
    Actor,
    RiderContext,
    VendorContext,
    get_auth_user,
    get_current_actor,
    get_current_rider,
    get_current_vendor,
    get_repository,
)
from app.infra.supabase_auth import AuthUser
from app.main import create_app

VENDOR_PROFILE_ID = "00000000-0000-4000-8000-000000000001"
VENDOR_ID = "00000000-0000-4000-8000-000000000002"
OTHER_VENDOR_ID = "00000000-0000-4000-8000-000000000003"
CUSTOMER_ID = "00000000-0000-4000-8000-000000000004"
ADDRESS_ID = "00000000-0000-4000-8000-000000000005"
DELIVERY_ID = "00000000-0000-4000-8000-000000000006"
RIDER_ID = "00000000-0000-4000-8000-000000000007"
RIDER_PROFILE_ID = "00000000-0000-4000-8000-000000000008"
OTHER_RIDER_ID = "00000000-0000-4000-8000-000000000009"
OTHER_RIDER_PROFILE_ID = "00000000-0000-4000-8000-00000000000a"


class FakeRepository:
    """The repository surface the rider and assignment routes touch."""

    def __init__(self) -> None:
        self.profiles: dict[str, dict[str, Any]] = {
            RIDER_PROFILE_ID: {
                "id": RIDER_PROFILE_ID,
                "full_name": "Ibrahim Bello",
                "phone_number": "08030000000",
                "email": "ibrahim@example.com",
                "role": "rider",
                "is_active": True,
            },
            OTHER_RIDER_PROFILE_ID: {
                "id": OTHER_RIDER_PROFILE_ID,
                "full_name": "Halima Yusuf",
                "phone_number": "08040000000",
                "email": "halima@example.com",
                "role": "rider",
                "is_active": True,
            },
        }
        self.riders: dict[str, dict[str, Any]] = {
            RIDER_ID: {
                "id": RIDER_ID,
                "profile_id": RIDER_PROFILE_ID,
                "vehicle_type": "motorcycle",
                "vehicle_registration": "KWA-123-AB",
                "availability_status": "available",
                "is_active": True,
                "created_at": "2026-12-20T10:00:00+00:00",
            },
            OTHER_RIDER_ID: {
                "id": OTHER_RIDER_ID,
                "profile_id": OTHER_RIDER_PROFILE_ID,
                "vehicle_type": "bicycle",
                "vehicle_registration": None,
                "availability_status": "available",
                "is_active": True,
                "created_at": "2026-12-20T11:00:00+00:00",
            },
        }
        self.deliveries: dict[str, dict[str, Any]] = {
            DELIVERY_ID: {
                "id": DELIVERY_ID,
                "vendor_id": VENDOR_ID,
                "reference": "WMI-7F3K2A",
                "status": "address_confirmed",
                "order_reference": "ORD-901",
                "delivery_notes": "Call at the gate",
                "rider_id": None,
                "created_at": "2026-12-20T12:00:00+00:00",
                "customers": {
                    "id": CUSTOMER_ID,
                    "full_name": "Aisha Suleiman",
                    "phone_number": "08050000000",
                    "preferred_language": "pcm",
                },
                "addresses": {
                    "id": ADDRESS_ID,
                    "original_description": "my house dey behind the filling station for Tanke",
                    "verification_status": "confirmed",
                    "formatted_address": "Tanke, Ilorin, Kwara",
                    "neighbourhood": "Tanke",
                    "latitude": 8.4966,
                    "longitude": 4.5421,
                    "precision_type": "street",
                },
            }
        }
        self.assignments: dict[str, dict[str, Any]] = {}
        self.audit: list[Any] = []
        self.sequence = 0

    # -- identity ----------------------------------------------------------

    async def get_profile(self, profile_id: str) -> dict[str, Any] | None:
        return self.profiles.get(profile_id)

    async def create_profile(self, **kwargs: Any) -> dict[str, Any]:
        row = {
            "id": kwargs["profile_id"],
            "full_name": kwargs["full_name"],
            "role": kwargs.get("role", "vendor"),
            "is_active": True,
            "phone_number": kwargs.get("phone_number"),
            "email": kwargs.get("email"),
        }
        self.profiles[row["id"]] = row
        return row

    async def get_rider_by_profile(self, profile_id: str) -> dict[str, Any] | None:
        for rider in self.riders.values():
            if rider["profile_id"] == profile_id:
                return rider
        return None

    async def create_rider(self, **kwargs: Any) -> dict[str, Any]:
        row = {
            "id": str(uuid4()),
            "profile_id": kwargs["profile_id"],
            "vehicle_type": kwargs.get("vehicle_type"),
            "vehicle_registration": kwargs.get("vehicle_registration"),
            "availability_status": "offline",
            "is_active": True,
            "created_at": "2026-12-20T15:00:00+00:00",
        }
        self.riders[row["id"]] = row
        return row

    async def get_rider(self, rider_id: str) -> dict[str, Any] | None:
        rider = self.riders.get(rider_id)
        if rider is None:
            return None
        return {**rider, "profiles": self.profiles.get(rider["profile_id"], {})}

    async def list_riders(
        self,
        *,
        availability: str | None = None,
        active_only: bool = True,
        limit: int = 50,
        offset: int = 0,
    ) -> list[dict[str, Any]]:
        rows = [await self.get_rider(rider_id) for rider_id in self.riders]
        found = [
            row
            for row in rows
            if row
            and (not active_only or row["is_active"])
            and (availability is None or row["availability_status"] == availability)
        ]
        return found[offset : offset + limit]

    async def update_rider(self, rider_id: str, patch: dict[str, Any]) -> list[dict[str, Any]]:
        self.riders[rider_id].update(patch)
        return [self.riders[rider_id]]

    # -- deliveries --------------------------------------------------------

    async def get_delivery(self, delivery_id: str) -> dict[str, Any] | None:
        return self.deliveries.get(delivery_id)

    async def update_delivery(
        self, delivery_id: str, patch: dict[str, Any]
    ) -> list[dict[str, Any]]:
        self.deliveries[delivery_id].update(patch)
        return [self.deliveries[delivery_id]]

    # -- assignments -------------------------------------------------------

    async def create_assignment(self, **kwargs: Any) -> dict[str, Any]:
        self.sequence += 1
        row = {
            "id": str(uuid4()),
            "delivery_id": kwargs["delivery_id"],
            "rider_id": kwargs["rider_id"],
            "assigned_by_profile_id": kwargs["assigned_by_profile_id"],
            "status": "active",
            "notes": kwargs.get("notes"),
            "assigned_at": f"2026-12-20T16:0{self.sequence}:00+00:00",
            "ended_at": None,
        }
        self.assignments[row["id"]] = row
        return row

    async def get_active_assignment(self, delivery_id: str) -> dict[str, Any] | None:
        for row in self.assignments.values():
            if row["delivery_id"] == delivery_id and row["status"] == "active":
                return row
        return None

    async def list_assignments(self, delivery_id: str) -> list[dict[str, Any]]:
        rows = [
            {
                **row,
                "riders": {
                    **self.riders[row["rider_id"]],
                    "profiles": self.profiles[self.riders[row["rider_id"]]["profile_id"]],
                },
            }
            for row in self.assignments.values()
            if row["delivery_id"] == delivery_id
        ]
        return sorted(rows, key=lambda row: row["assigned_at"], reverse=True)

    async def update_assignment(
        self, assignment_id: str, patch: dict[str, Any]
    ) -> list[dict[str, Any]]:
        self.assignments[assignment_id].update(patch)
        return [self.assignments[assignment_id]]

    async def list_rider_assignments(
        self, rider_id: str, *, status: str | None = "active"
    ) -> list[dict[str, Any]]:
        return [
            {**row, "deliveries": self.deliveries.get(row["delivery_id"], {})}
            for row in self.assignments.values()
            if row["rider_id"] == rider_id and (status is None or row["status"] == status)
        ]

    async def append_audit(self, event: Any) -> None:
        self.audit.append(event)


VENDOR = VendorContext(
    profile={"id": VENDOR_PROFILE_ID, "role": "vendor"},
    vendor={"id": VENDOR_ID},
)
AUTH_USER = AuthUser(
    id=RIDER_PROFILE_ID, email="newrider@example.com", full_name="New Rider", role="authenticated"
)


def _client(
    monkeypatch: pytest.MonkeyPatch,
    *,
    repo: FakeRepository,
    vendor: VendorContext = VENDOR,
) -> TestClient:
    application = create_app()
    application.dependency_overrides[get_repository] = lambda: repo
    application.dependency_overrides[get_current_vendor] = lambda: vendor
    application.dependency_overrides[get_current_rider] = lambda: RiderContext(
        profile=repo.profiles[RIDER_PROFILE_ID], rider=repo.riders[RIDER_ID]
    )
    application.dependency_overrides[get_auth_user] = lambda: AUTH_USER
    return TestClient(application)


def _repo() -> FakeRepository:
    return FakeRepository()


def _assign(client: TestClient, rider_id: str = RIDER_ID, **extra: Any) -> Any:
    return client.post(
        f"/api/v1/deliveries/{DELIVERY_ID}/assign-rider",
        json={"rider_id": rider_id, **extra},
    )


# ---------------------------------------------------------------------------
# Vendor assigning a rider
# ---------------------------------------------------------------------------


def test_a_confirmed_delivery_is_assigned_and_the_rider_is_marked_busy(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo = _repo()
    client = _client(monkeypatch, repo=repo)

    response = _assign(client)

    assert response.status_code == 201
    data = response.json()["data"]
    assert data["rider_id"] == RIDER_ID
    assert data["rider_name"] == "Ibrahim Bello"
    assert data["status"] == "active"
    assert repo.deliveries[DELIVERY_ID]["status"] == "assigned"
    assert repo.deliveries[DELIVERY_ID]["rider_id"] == RIDER_ID
    assert repo.riders[RIDER_ID]["availability_status"] == "busy"
    assert repo.audit[-1].action == "delivery.rider_assigned"
    assert repo.audit[-1].metadata["override"] is False


def test_an_unconfirmed_address_needs_a_written_reason_and_changes_nothing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo = _repo()
    repo.deliveries[DELIVERY_ID]["status"] = "awaiting_address"
    repo.deliveries[DELIVERY_ID]["addresses"]["verification_status"] = "pending"
    client = _client(monkeypatch, repo=repo)

    response = _assign(client)

    assert response.status_code == 409
    assert "override_reason" in response.json()["message"]
    assert repo.assignments == {}
    assert repo.deliveries[DELIVERY_ID]["status"] == "awaiting_address"
    assert repo.riders[RIDER_ID]["availability_status"] == "available"


def test_an_override_with_a_reason_is_recorded_in_the_audit_log(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo = _repo()
    repo.deliveries[DELIVERY_ID]["status"] = "awaiting_address"
    repo.deliveries[DELIVERY_ID]["addresses"]["verification_status"] = "pending"
    client = _client(monkeypatch, repo=repo)

    response = _assign(client, override_reason="customer on the phone, leaving now")

    assert response.status_code == 201
    assert repo.audit[-1].metadata["override"] is True
    assert repo.audit[-1].metadata["override_reason"] == "customer on the phone, leaving now"
    assert repo.deliveries[DELIVERY_ID]["status"] == "assigned"


@pytest.mark.parametrize(
    ("field", "value", "expected"),
    [
        ("availability_status", "busy", "not available"),
        ("availability_status", "offline", "not available"),
        ("is_active", False, "not active"),
    ],
)
def test_a_rider_who_cannot_work_is_refused(
    monkeypatch: pytest.MonkeyPatch, field: str, value: Any, expected: str
) -> None:
    repo = _repo()
    repo.riders[RIDER_ID][field] = value
    client = _client(monkeypatch, repo=repo)

    response = _assign(client)

    assert response.status_code == 409
    assert expected in response.json()["message"]
    assert repo.assignments == {}


def test_an_unknown_rider_is_a_404(monkeypatch: pytest.MonkeyPatch) -> None:
    repo = _repo()
    client = _client(monkeypatch, repo=repo)

    response = _assign(client, rider_id=str(uuid4()))

    assert response.status_code == 404
    assert response.json()["message"] == "Rider not found"


def test_another_vendors_delivery_is_a_404(monkeypatch: pytest.MonkeyPatch) -> None:
    repo = _repo()
    repo.deliveries[DELIVERY_ID]["vendor_id"] = OTHER_VENDOR_ID
    client = _client(monkeypatch, repo=repo)

    response = _assign(client)

    assert response.status_code == 404
    assert repo.assignments == {}


def test_a_delivery_already_on_the_road_cannot_be_assigned(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo = _repo()
    repo.deliveries[DELIVERY_ID]["status"] = "picked_up"
    client = _client(monkeypatch, repo=repo)

    response = _assign(client)

    assert response.status_code == 409
    assert "picked_up" in response.json()["message"]


def test_reassignment_closes_the_old_assignment_and_frees_the_old_rider(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo = _repo()
    client = _client(monkeypatch, repo=repo)
    _assign(client)
    first_id = next(iter(repo.assignments))

    response = _assign(client, rider_id=OTHER_RIDER_ID)

    assert response.status_code == 201
    assert repo.assignments[first_id]["status"] == "reassigned"
    assert repo.assignments[first_id]["ended_at"] is not None
    assert repo.riders[RIDER_ID]["availability_status"] == "available"
    assert repo.riders[OTHER_RIDER_ID]["availability_status"] == "busy"
    active = [row for row in repo.assignments.values() if row["status"] == "active"]
    assert len(active) == 1
    assert active[0]["rider_id"] == OTHER_RIDER_ID
    assert repo.deliveries[DELIVERY_ID]["rider_id"] == OTHER_RIDER_ID
    assert repo.audit[-1].metadata["replaced_assignment_id"] == first_id


def test_the_history_lists_both_assignments_newest_first(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo = _repo()
    client = _client(monkeypatch, repo=repo)
    _assign(client)
    _assign(client, rider_id=OTHER_RIDER_ID)

    response = client.get(f"/api/v1/deliveries/{DELIVERY_ID}/rider-assignments")

    assert response.status_code == 200
    items = response.json()["data"]["items"]
    assert [item["rider_name"] for item in items] == ["Halima Yusuf", "Ibrahim Bello"]
    assert items[0]["status"] == "active"
    assert items[1]["status"] == "reassigned"


def test_the_history_of_another_vendors_delivery_is_a_404(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo = _repo()
    repo.deliveries[DELIVERY_ID]["vendor_id"] = OTHER_VENDOR_ID
    client = _client(monkeypatch, repo=repo)

    response = client.get(f"/api/v1/deliveries/{DELIVERY_ID}/rider-assignments")

    assert response.status_code == 404


def test_the_vendor_rider_list_can_be_filtered_by_availability(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo = _repo()
    repo.riders[RIDER_ID]["availability_status"] = "busy"
    client = _client(monkeypatch, repo=repo)

    everyone = client.get("/api/v1/riders")
    free = client.get("/api/v1/riders", params={"availability": "available"})

    assert everyone.status_code == 200
    assert {row["full_name"] for row in everyone.json()["data"]["items"]} == {
        "Ibrahim Bello",
        "Halima Yusuf",
    }
    assert [row["full_name"] for row in free.json()["data"]["items"]] == ["Halima Yusuf"]


# ---------------------------------------------------------------------------
# Rider registration and own profile
# ---------------------------------------------------------------------------


def test_a_new_account_registers_as_a_rider_and_starts_offline(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo = _repo()
    repo.riders.pop(RIDER_ID)
    repo.profiles.pop(RIDER_PROFILE_ID)
    client = _client(monkeypatch, repo=repo)

    response = client.post(
        "/api/v1/riders",
        json={"vehicle_type": "tricycle", "vehicle_registration": "KWA-555-XY"},
    )

    assert response.status_code == 201
    data = response.json()["data"]
    assert data["full_name"] == "New Rider"
    assert data["vehicle_type"] == "tricycle"
    assert data["availability_status"] == "offline"
    assert repo.profiles[RIDER_PROFILE_ID]["role"] == "rider"
    assert repo.audit[-1].action == "rider.registered"


def test_a_vendor_account_cannot_register_as_a_rider(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo = _repo()
    repo.profiles[RIDER_PROFILE_ID] = {
        **repo.profiles[RIDER_PROFILE_ID],
        "role": "vendor",
    }
    repo.riders.pop(RIDER_ID)
    client = _client(monkeypatch, repo=repo)

    response = client.post("/api/v1/riders", json={"vehicle_type": "motorcycle"})

    assert response.status_code == 403
    assert "rider account" in response.json()["message"].lower()


def test_registering_twice_is_a_409(monkeypatch: pytest.MonkeyPatch) -> None:
    repo = _repo()
    client = _client(monkeypatch, repo=repo)

    response = client.post("/api/v1/riders", json={"vehicle_type": "motorcycle"})

    assert response.status_code == 409


def test_the_rider_reads_their_own_row(monkeypatch: pytest.MonkeyPatch) -> None:
    repo = _repo()
    client = _client(monkeypatch, repo=repo)

    response = client.get("/api/v1/riders/me")

    assert response.status_code == 200
    data = response.json()["data"]
    assert data["full_name"] == "Ibrahim Bello"
    assert data["vehicle_type"] == "motorcycle"


def test_a_vendor_calling_the_rider_routes_is_a_403(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo = _repo()
    application = create_app()
    application.dependency_overrides[get_repository] = lambda: repo
    application.dependency_overrides[get_current_actor] = lambda: Actor(
        profile={"id": VENDOR_PROFILE_ID, "role": "vendor", "is_active": True},
        vendor={"id": VENDOR_ID},
        rider=None,
        identity_source="access_token",
    )
    client = TestClient(application)

    response = client.get("/api/v1/riders/me")

    assert response.status_code == 403
    assert "Rider account required" in response.json()["message"]


def test_a_rider_goes_offline_and_back(monkeypatch: pytest.MonkeyPatch) -> None:
    repo = _repo()
    client = _client(monkeypatch, repo=repo)

    offline = client.patch("/api/v1/riders/me", json={"availability_status": "offline"})

    assert offline.status_code == 200
    assert offline.json()["data"]["availability_status"] == "offline"
    assert repo.riders[RIDER_ID]["availability_status"] == "offline"

    online = client.patch("/api/v1/riders/me", json={"availability_status": "available"})

    assert online.status_code == 200
    assert online.json()["data"]["availability_status"] == "available"
    assert [event.action for event in repo.audit] == [
        "rider.availability_changed",
        "rider.availability_changed",
    ]


def test_a_rider_holding_a_delivery_cannot_go_offline(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo = _repo()
    client = _client(monkeypatch, repo=repo)
    _assign(client)

    response = client.patch("/api/v1/riders/me", json={"availability_status": "offline"})

    assert response.status_code == 409
    assert repo.riders[RIDER_ID]["availability_status"] == "busy"


def test_a_rider_cannot_mark_themselves_busy(monkeypatch: pytest.MonkeyPatch) -> None:
    repo = _repo()
    client = _client(monkeypatch, repo=repo)

    response = client.patch("/api/v1/riders/me", json={"availability_status": "busy"})

    assert response.status_code == 422


# ---------------------------------------------------------------------------
# Rider deliveries and status
# ---------------------------------------------------------------------------


def test_the_rider_sees_the_confirmed_destination_next_to_the_original_words(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo = _repo()
    repo.deliveries[DELIVERY_ID]["addresses"]["address_landmarks"] = [
        {"landmark_name": "Big mosque"},
        {"landmark_name": "Filling station"},
    ]
    client = _client(monkeypatch, repo=repo)
    _assign(client)

    response = client.get("/api/v1/riders/me/deliveries")

    assert response.status_code == 200
    item = response.json()["data"]["items"][0]
    assert item["reference"] == "WMI-7F3K2A"
    assert item["confirmed_destination"]["formatted_address"] == "Tanke, Ilorin, Kwara"
    assert item["confirmed_destination"]["neighbourhood"] == "Tanke"
    assert item["confirmed_destination"]["latitude"] == 8.4966
    assert item["confirmed_destination"]["landmarks"] == ["Big mosque", "Filling station"]
    assert item["original_description"].startswith("my house dey behind")


def test_an_unconfirmed_address_has_no_destination_block(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo = _repo()
    repo.deliveries[DELIVERY_ID]["addresses"]["verification_status"] = "candidate_found"
    repo.deliveries[DELIVERY_ID]["status"] = "awaiting_address"
    client = _client(monkeypatch, repo=repo)
    _assign(client, override_reason="customer on the phone, leaving now")

    item = client.get("/api/v1/riders/me/deliveries").json()["data"]["items"][0]

    assert item["confirmed_destination"] is None
    assert item["original_description"].startswith("my house dey behind")


def test_another_riders_delivery_is_a_404(monkeypatch: pytest.MonkeyPatch) -> None:
    repo = _repo()
    repo.riders[RIDER_ID]["availability_status"] = "available"
    client = _client(monkeypatch, repo=repo)
    _assign(client, rider_id=OTHER_RIDER_ID)

    detail = client.get(f"/api/v1/riders/me/deliveries/{DELIVERY_ID}")
    status = client.post(
        f"/api/v1/riders/me/deliveries/{DELIVERY_ID}/status", json={"status": "picked_up"}
    )
    issue = client.post(
        f"/api/v1/riders/me/deliveries/{DELIVERY_ID}/report-issue",
        json={"note": "the gate was locked by security"},
    )

    assert detail.status_code == 404
    assert status.status_code == 404
    assert issue.status_code == 404
    assert repo.deliveries[DELIVERY_ID]["status"] == "assigned"


def test_a_rider_cannot_skip_a_step(monkeypatch: pytest.MonkeyPatch) -> None:
    repo = _repo()
    client = _client(monkeypatch, repo=repo)
    _assign(client)

    response = client.post(
        f"/api/v1/riders/me/deliveries/{DELIVERY_ID}/status", json={"status": "delivered"}
    )

    assert response.status_code == 409
    assert "cannot move from 'assigned' to 'delivered'" in response.json()["message"]
    assert repo.deliveries[DELIVERY_ID]["status"] == "assigned"


def test_delivering_closes_the_assignment_and_frees_the_rider(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo = _repo()
    client = _client(monkeypatch, repo=repo)
    _assign(client)

    for status in ("picked_up", "in_transit", "arrived", "delivered"):
        response = client.post(
            f"/api/v1/riders/me/deliveries/{DELIVERY_ID}/status", json={"status": status}
        )
        assert response.status_code == 200, response.json()
        assert response.json()["data"]["status"] == status

    assignment = repo.assignments[next(iter(repo.assignments))]
    assert assignment["status"] == "unassigned"
    assert assignment["ended_at"] is not None
    assert repo.riders[RIDER_ID]["availability_status"] == "available"
    assert client.get("/api/v1/riders/me/deliveries").json()["data"]["items"] == []
    assert repo.audit[-1].action == "delivery.status_changed"
    assert repo.audit[-1].metadata == {
        "from": "arrived",
        "to": "delivered",
        "assignment_id": assignment["id"],
    }


def test_a_failed_delivery_also_frees_the_rider(monkeypatch: pytest.MonkeyPatch) -> None:
    repo = _repo()
    client = _client(monkeypatch, repo=repo)
    _assign(client)

    response = client.post(
        f"/api/v1/riders/me/deliveries/{DELIVERY_ID}/status",
        json={"status": "delivery_failed"},
    )

    assert response.status_code == 409  # assigned -> delivery_failed is not an edge
    client.post(
        f"/api/v1/riders/me/deliveries/{DELIVERY_ID}/status", json={"status": "picked_up"}
    )
    failed = client.post(
        f"/api/v1/riders/me/deliveries/{DELIVERY_ID}/status",
        json={"status": "delivery_failed"},
    )
    assert failed.status_code == 200
    assert repo.riders[RIDER_ID]["availability_status"] == "available"
    assert repo.deliveries[DELIVERY_ID]["status"] == "delivery_failed"


def test_a_closed_delivery_cannot_be_moved_again(monkeypatch: pytest.MonkeyPatch) -> None:
    repo = _repo()
    client = _client(monkeypatch, repo=repo)
    _assign(client)
    for status in ("picked_up", "in_transit", "arrived", "delivered"):
        client.post(
            f"/api/v1/riders/me/deliveries/{DELIVERY_ID}/status", json={"status": status}
        )

    response = client.post(
        f"/api/v1/riders/me/deliveries/{DELIVERY_ID}/status",
        json={"status": "delivery_failed"},
    )

    assert response.status_code == 404  # the assignment is closed, so the job is out of reach
    assert repo.deliveries[DELIVERY_ID]["status"] == "delivered"


def test_the_rider_cannot_set_assigned_or_cancelled(monkeypatch: pytest.MonkeyPatch) -> None:
    repo = _repo()
    client = _client(monkeypatch, repo=repo)
    _assign(client)

    for status in ("assigned", "cancelled", "address_confirmed"):
        response = client.post(
            f"/api/v1/riders/me/deliveries/{DELIVERY_ID}/status", json={"status": status}
        )
        assert response.status_code == 422


def test_a_short_issue_note_is_refused_and_a_real_one_is_recorded(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo = _repo()
    client = _client(monkeypatch, repo=repo)
    _assign(client)

    short = client.post(
        f"/api/v1/riders/me/deliveries/{DELIVERY_ID}/report-issue", json={"note": "no gate"}
    )
    real = client.post(
        f"/api/v1/riders/me/deliveries/{DELIVERY_ID}/report-issue",
        json={"note": "the gate was locked by security and nobody answered"},
    )

    assert short.status_code == 409
    assert real.status_code == 200
    assert real.json()["data"]["note"] == "the gate was locked by security and nobody answered"
    assert repo.audit[-1].action == "delivery.issue_reported"
    assert repo.deliveries[DELIVERY_ID]["status"] == "assigned"  # reporting does not end the job


def test_include_completed_lists_finished_deliveries_and_excludes_reassigned(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo = _repo()
    client = _client(monkeypatch, repo=repo)
    _assign(client)
    for status in ("picked_up", "in_transit", "arrived", "delivered"):
        client.post(
            f"/api/v1/riders/me/deliveries/{DELIVERY_ID}/status", json={"status": status}
        )

    other_delivery_id = str(uuid4())
    repo.deliveries[other_delivery_id] = {
        **repo.deliveries[DELIVERY_ID],
        "id": other_delivery_id,
        "reference": "WAMI-2026-00002",
        "status": "address_confirmed",
        "rider_id": None,
    }
    _assign(client, delivery_id=other_delivery_id, rider_id=RIDER_ID)
    _assign(client, delivery_id=other_delivery_id, rider_id=OTHER_RIDER_ID)

    active_only = client.get("/api/v1/riders/me/deliveries")
    with_history = client.get("/api/v1/riders/me/deliveries?include_completed=true")
    detail = client.get(f"/api/v1/riders/me/deliveries/{DELIVERY_ID}")
    reassigned_detail = client.get(f"/api/v1/riders/me/deliveries/{other_delivery_id}")

    assert active_only.status_code == 200
    assert active_only.json()["data"]["items"] == []
    assert with_history.status_code == 200
    items = with_history.json()["data"]["items"]
    assert [item["id"] for item in items] == [DELIVERY_ID]
    assert items[0]["status"] == "delivered"
    assert detail.status_code == 200
    assert detail.json()["data"]["status"] == "delivered"
    assert reassigned_detail.status_code == 404

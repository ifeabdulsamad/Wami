"""Rules that must hold before anything is written to the database.

These tests do not touch the network. The live end-to-end run against the hosted
project is recorded separately in state.md.
"""

from __future__ import annotations

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.api.v1.endpoints.public_verify import _advance_address, _advance_session
from app.core.config import Settings
from app.domain.verification import SessionStatus, VerificationStatus
from app.main import app
from app.schemas.verification import ConfirmRequest, GpsSubmission

client = TestClient(app)


def test_advance_address_walks_documented_steps() -> None:
    assert _advance_address("in_progress", VerificationStatus.AWAITING_CONFIRMATION) == (
        "awaiting_confirmation"
    )
    assert _advance_address("pending", VerificationStatus.CANDIDATE_FOUND) == "candidate_found"
    assert _advance_address("confirmed", VerificationStatus.CONFIRMED) == "confirmed"


def test_advance_address_refuses_to_move_backwards() -> None:
    with pytest.raises(HTTPException) as exc:
        _advance_address("confirmed", VerificationStatus.CANDIDATE_FOUND)
    assert exc.value.status_code == 409


def test_advance_session_to_confirmation() -> None:
    assert _advance_session("collecting_information", SessionStatus.AWAITING_CONFIRMATION) == (
        "awaiting_confirmation"
    )
    assert _advance_session("awaiting_confirmation", SessionStatus.CONFIRMED) == "confirmed"


def test_confirmation_must_be_literally_true() -> None:
    with pytest.raises(ValidationError):
        ConfirmRequest(candidate_id="b09bf924-ba43-4992-896f-11d48f6f675f", confirmation=False)


def test_gps_coordinates_are_range_checked() -> None:
    with pytest.raises(ValidationError):
        GpsSubmission(latitude=200.0, longitude=4.5)
    assert GpsSubmission(latitude=8.4966, longitude=4.5421).longitude == 4.5421


def test_endpoints_refuse_requests_without_the_development_bypass(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """With the bypass off there is no identity, so the vendor routes must say 401."""
    import app.api.deps as deps

    monkeypatch.setattr(
        deps,
        "get_settings",
        lambda: Settings(
            app_env="production",
            dev_auth_bypass=False,
            supabase_url="https://example.supabase.co",
            supabase_service_role_key="not-a-real-key",
        ),
    )

    response = client.post(
        "/api/v1/deliveries",
        json={
            "customer": {"full_name": "Aisha Bello"},
            "address": {"original_description": "behind the filling station for Tanke"},
        },
    )
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "UNAUTHORIZED"

"""Authentication tests: token verification and the identity seam.

No network and no database. GoTrue is replaced by a stub through ``deps.verify_access_token``
and the repository by an in-memory fake, so these tests prove the rules the API enforces
before any query runs. The live run against the hosted project is recorded in state.md.
"""

from __future__ import annotations

import io
import json
import urllib.error
import urllib.request
from typing import Any

import pytest
from fastapi.testclient import TestClient

import app.api.deps as deps
from app.api.deps import get_repository
from app.core.config import Settings
from app.domain.audit import AuditEvent
from app.infra import supabase_auth
from app.infra.supabase_auth import (
    AuthUnavailableError,
    AuthUser,
    InvalidTokenError,
    verify_access_token,
)
from app.main import app

client = TestClient(app)

VENDOR_PROFILE_ID = "11111111-1111-4111-8111-111111111111"
VENDOR_ID = "22222222-2222-4222-8222-222222222222"
RIDER_PROFILE_ID = "33333333-3333-4333-8333-333333333333"
RIDER_ID = "44444444-4444-4444-8444-444444444444"
NO_PROFILE_ID = "55555555-5555-4555-8555-555555555555"


# -- GoTrue client (unit) ------------------------------------------------------


class _FakeResponse:
    def __init__(self, body: dict[str, Any]) -> None:
        self._body = json.dumps(body).encode()

    def read(self) -> bytes:
        return self._body

    def __enter__(self) -> _FakeResponse:
        return self

    def __exit__(self, *_: object) -> None:
        return None


def _http_error(code: int) -> urllib.error.HTTPError:
    return urllib.error.HTTPError(
        url="https://example.supabase.co/auth/v1/user",
        code=code,
        msg="error",
        hdrs=None,  # type: ignore[arg-type]
        fp=io.BytesIO(b"{}"),
    )


def test_verifier_returns_the_user_for_a_valid_token(monkeypatch: pytest.MonkeyPatch) -> None:
    seen: dict[str, Any] = {}

    def fake_urlopen(request: urllib.request.Request, timeout: float) -> _FakeResponse:
        seen["url"] = request.full_url
        seen["apikey"] = request.headers.get("Apikey")
        seen["authorization"] = request.headers.get("Authorization")
        return _FakeResponse(
            {
                "id": VENDOR_PROFILE_ID,
                "email": "vendor@example.com",
                "role": "authenticated",
                "user_metadata": {"full_name": "Aisha Bello"},
            }
        )

    monkeypatch.setattr(supabase_auth.urllib.request, "urlopen", fake_urlopen)

    user = _run(
        verify_access_token(
            "token-value", base_url="https://example.supabase.co", api_key="service-key"
        )
    )
    assert user.id == VENDOR_PROFILE_ID
    assert user.email == "vendor@example.com"
    assert user.full_name == "Aisha Bello"
    assert seen["url"] == "https://example.supabase.co/auth/v1/user"
    assert seen["apikey"] == "service-key"
    assert seen["authorization"] == "Bearer token-value"


@pytest.mark.parametrize("code", [401, 403])
def test_verifier_rejects_invalid_or_expired_tokens(
    monkeypatch: pytest.MonkeyPatch, code: int
) -> None:
    def fake_urlopen(request: urllib.request.Request, timeout: float) -> _FakeResponse:
        raise _http_error(code)

    monkeypatch.setattr(supabase_auth.urllib.request, "urlopen", fake_urlopen)

    with pytest.raises(InvalidTokenError):
        _run(
            verify_access_token(
                "token-value", base_url="https://example.supabase.co", api_key="service-key"
            )
        )


def test_verifier_reports_provider_failure_as_unavailable(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def fake_urlopen(request: urllib.request.Request, timeout: float) -> _FakeResponse:
        raise _http_error(502)

    monkeypatch.setattr(supabase_auth.urllib.request, "urlopen", fake_urlopen)

    with pytest.raises(AuthUnavailableError):
        _run(
            verify_access_token(
                "token-value", base_url="https://example.supabase.co", api_key="service-key"
            )
        )


def test_verifier_reports_network_failure_as_unavailable(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def fake_urlopen(request: urllib.request.Request, timeout: float) -> _FakeResponse:
        raise urllib.error.URLError("dns failure")

    monkeypatch.setattr(supabase_auth.urllib.request, "urlopen", fake_urlopen)

    with pytest.raises(AuthUnavailableError):
        _run(
            verify_access_token(
                "token-value", base_url="https://example.supabase.co", api_key="service-key"
            )
        )


def test_verifier_refuses_to_guess_without_configuration() -> None:
    with pytest.raises(AuthUnavailableError):
        _run(verify_access_token("token-value", base_url=None, api_key=None))
    with pytest.raises(InvalidTokenError):
        _run(
            verify_access_token(
                "  ", base_url="https://example.supabase.co", api_key="service-key"
            )
        )


def test_token_is_never_echoed_in_an_error(monkeypatch: pytest.MonkeyPatch) -> None:
    def fake_urlopen(request: urllib.request.Request, timeout: float) -> _FakeResponse:
        raise _http_error(401)

    monkeypatch.setattr(supabase_auth.urllib.request, "urlopen", fake_urlopen)
    secret = "eyJhbGciOiJIUzI1NiJ9.super-secret-token-body.signature"
    try:
        _run(verify_access_token(secret, base_url="https://example.supabase.co", api_key="k"))
    except InvalidTokenError as error:
        assert secret not in str(error)
    else:  # pragma: no cover - the call above must raise
        raise AssertionError("expected InvalidTokenError")


# -- Identity seam (HTTP) -------------------------------------------------------


class FakeRepository:
    """In-memory stand-in for the few repository calls the identity path makes."""

    def __init__(
        self,
        profiles: dict[str, dict[str, Any]] | None = None,
        vendors: dict[str, dict[str, Any]] | None = None,
        riders: dict[str, dict[str, Any]] | None = None,
    ) -> None:
        self.profiles = profiles or {}
        self.vendors = vendors or {}
        self.riders = riders or {}
        self.audit: list[AuditEvent] = []

    async def get_profile(self, profile_id: str) -> dict[str, Any] | None:
        return self.profiles.get(profile_id)

    async def get_vendor_by_profile(self, profile_id: str) -> dict[str, Any] | None:
        return self.vendors.get(profile_id)

    async def get_rider_by_profile(self, profile_id: str) -> dict[str, Any] | None:
        return self.riders.get(profile_id)

    async def create_profile(
        self,
        *,
        profile_id: str,
        full_name: str,
        email: str | None,
        role: str = "vendor",
        phone_number: str | None = None,
    ) -> dict[str, Any]:
        row = {
            "id": profile_id,
            "full_name": full_name,
            "email": email,
            "role": role,
            "preferred_language": "en",
            "is_active": True,
        }
        self.profiles[profile_id] = row
        return row

    async def create_vendor(
        self, *, profile_id: str, business_name: str, **rest: Any
    ) -> dict[str, Any]:
        row = {
            "id": VENDOR_ID,
            "profile_id": profile_id,
            "business_name": business_name,
            "default_language": rest.get("default_language", "en"),
            "business_phone": rest.get("business_phone"),
            "business_email": rest.get("business_email"),
            "business_address": rest.get("business_address"),
            "is_active": True,
        }
        self.vendors[profile_id] = row
        return row

    async def append_audit(self, event: AuditEvent) -> None:
        self.audit.append(event)


def _vendor_profile(profile_id: str = VENDOR_PROFILE_ID) -> dict[str, Any]:
    return {
        "id": profile_id,
        "full_name": "Aisha Bello",
        "email": "vendor@example.com",
        "role": "vendor",
        "preferred_language": "en",
        "is_active": True,
    }


def _vendor_row(profile_id: str = VENDOR_PROFILE_ID) -> dict[str, Any]:
    return {
        "id": VENDOR_ID,
        "profile_id": profile_id,
        "business_name": "LUIPHYX Stores",
        "business_phone": "+2348000000000",
        "business_email": "shop@example.com",
        "business_address": "Ilorin, Kwara State",
        "default_language": "en",
        "is_active": True,
    }


def _settings(*, bypass: bool = False, app_env: str = "production") -> Settings:
    return Settings(
        app_env=app_env,
        dev_auth_bypass=bypass,
        dev_vendor_profile_id=VENDOR_PROFILE_ID if bypass else None,
        supabase_url="https://example.supabase.co",
        supabase_service_role_key="service-key",
    )


@pytest.fixture(autouse=True)
def _clear_overrides() -> Any:
    yield
    app.dependency_overrides.clear()


def _configure(
    monkeypatch: pytest.MonkeyPatch,
    repo: FakeRepository,
    *,
    verify: Any,
    bypass: bool = False,
    app_env: str = "production",
) -> None:
    monkeypatch.setattr(deps, "get_settings", lambda: _settings(bypass=bypass, app_env=app_env))
    monkeypatch.setattr(deps, "verify_access_token", verify)
    app.dependency_overrides[get_repository] = lambda: repo


async def _valid_user(token: str, **_: Any) -> AuthUser:
    if token == "valid":
        return AuthUser(
            id=VENDOR_PROFILE_ID, email="vendor@example.com", full_name=None, role="authenticated"
        )
    if token == "rider":
        return AuthUser(
            id=RIDER_PROFILE_ID, email="rider@example.com", full_name=None, role="authenticated"
        )
    if token == "unknown":
        return AuthUser(
            id=NO_PROFILE_ID, email="new@example.com", full_name="New Vendor", role="authenticated"
        )
    raise InvalidTokenError("invalid")


def test_me_requires_a_token_when_bypass_is_off(monkeypatch: pytest.MonkeyPatch) -> None:
    _configure(monkeypatch, FakeRepository(), verify=_valid_user)
    response = client.get("/api/v1/auth/me")
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "UNAUTHORIZED"


def test_invalid_token_is_401_even_with_bypass_on(monkeypatch: pytest.MonkeyPatch) -> None:
    """A broken client must not silently become the development vendor."""
    repo = FakeRepository(
        {VENDOR_PROFILE_ID: _vendor_profile()}, {VENDOR_PROFILE_ID: _vendor_row()}
    )
    _configure(monkeypatch, repo, verify=_valid_user, bypass=True, app_env="development")
    response = client.get("/api/v1/auth/me", headers={"Authorization": "Bearer bad"})
    assert response.status_code == 401


def test_non_bearer_authorization_header_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    repo = FakeRepository(
        {VENDOR_PROFILE_ID: _vendor_profile()}, {VENDOR_PROFILE_ID: _vendor_row()}
    )
    _configure(monkeypatch, repo, verify=_valid_user, bypass=True, app_env="development")
    response = client.get("/api/v1/auth/me", headers={"Authorization": "Basic dXNlcjpwYXNz"})
    assert response.status_code == 401


def test_valid_token_returns_profile_and_vendor(monkeypatch: pytest.MonkeyPatch) -> None:
    repo = FakeRepository(
        {VENDOR_PROFILE_ID: _vendor_profile()}, {VENDOR_PROFILE_ID: _vendor_row()}
    )
    _configure(monkeypatch, repo, verify=_valid_user)

    response = client.get("/api/v1/auth/me", headers={"Authorization": "Bearer valid"})
    assert response.status_code == 200
    data = response.json()["data"]
    assert data["id"] == VENDOR_PROFILE_ID
    assert data["role"] == "vendor"
    assert data["identity_source"] == "access_token"
    assert data["vendor"]["business_name"] == "LUIPHYX Stores"
    assert data["rider"] is None


def test_valid_token_without_a_profile_is_403(monkeypatch: pytest.MonkeyPatch) -> None:
    _configure(monkeypatch, FakeRepository(), verify=_valid_user)
    response = client.get("/api/v1/auth/me", headers={"Authorization": "Bearer unknown"})
    assert response.status_code == 403
    assert "no Wami profile" in response.json()["message"]


def test_vendor_account_without_a_business_row_cannot_use_vendor_routes(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo = FakeRepository({VENDOR_PROFILE_ID: _vendor_profile()}, {})
    _configure(monkeypatch, repo, verify=_valid_user)

    me = client.get("/api/v1/auth/me", headers={"Authorization": "Bearer valid"})
    assert me.status_code == 200
    assert me.json()["data"]["vendor"] is None

    deliveries = client.get("/api/v1/deliveries", headers={"Authorization": "Bearer valid"})
    assert deliveries.status_code == 403
    assert "POST /api/v1/vendors" in deliveries.json()["message"]


def test_rider_cannot_use_vendor_routes(monkeypatch: pytest.MonkeyPatch) -> None:
    rider_profile = {
        "id": RIDER_PROFILE_ID,
        "full_name": "Rider One",
        "email": "rider@example.com",
        "role": "rider",
        "preferred_language": "en",
        "is_active": True,
    }
    rider_row = {
        "id": RIDER_ID,
        "profile_id": RIDER_PROFILE_ID,
        "vehicle_type": "motorcycle",
        "availability_status": "offline",
        "is_active": True,
    }
    repo = FakeRepository({RIDER_PROFILE_ID: rider_profile}, {}, {RIDER_PROFILE_ID: rider_row})
    _configure(monkeypatch, repo, verify=_valid_user)

    me = client.get("/api/v1/auth/me", headers={"Authorization": "Bearer rider"})
    assert me.status_code == 200
    assert me.json()["data"]["rider"]["id"] == RIDER_ID

    deliveries = client.get("/api/v1/deliveries", headers={"Authorization": "Bearer rider"})
    assert deliveries.status_code == 403


def test_disabled_account_is_403(monkeypatch: pytest.MonkeyPatch) -> None:
    disabled = {**_vendor_profile(), "is_active": False}
    repo = FakeRepository({VENDOR_PROFILE_ID: disabled}, {VENDOR_PROFILE_ID: _vendor_row()})
    _configure(monkeypatch, repo, verify=_valid_user)
    response = client.get("/api/v1/auth/me", headers={"Authorization": "Bearer valid"})
    assert response.status_code == 403


def test_provider_outage_is_503_not_401(monkeypatch: pytest.MonkeyPatch) -> None:
    async def unavailable(token: str, **_: Any) -> AuthUser:
        raise AuthUnavailableError("Authentication provider is unreachable")

    repo = FakeRepository(
        {VENDOR_PROFILE_ID: _vendor_profile()}, {VENDOR_PROFILE_ID: _vendor_row()}
    )
    _configure(monkeypatch, repo, verify=unavailable)
    response = client.get("/api/v1/auth/me", headers={"Authorization": "Bearer valid"})
    assert response.status_code == 503


def test_development_bypass_still_resolves_the_configured_vendor(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo = FakeRepository(
        {VENDOR_PROFILE_ID: _vendor_profile()}, {VENDOR_PROFILE_ID: _vendor_row()}
    )
    _configure(monkeypatch, repo, verify=_valid_user, bypass=True, app_env="development")

    response = client.get("/api/v1/auth/me")
    assert response.status_code == 200
    assert response.json()["data"]["identity_source"] == "development_bypass"


def test_bypass_is_refused_outside_development(monkeypatch: pytest.MonkeyPatch) -> None:
    repo = FakeRepository(
        {VENDOR_PROFILE_ID: _vendor_profile()}, {VENDOR_PROFILE_ID: _vendor_row()}
    )
    _configure(monkeypatch, repo, verify=_valid_user, bypass=True, app_env="production")
    response = client.get("/api/v1/auth/me")
    assert response.status_code == 401


# -- Vendor onboarding ----------------------------------------------------------


def test_vendor_registration_creates_profile_and_vendor(monkeypatch: pytest.MonkeyPatch) -> None:
    repo = FakeRepository()
    _configure(monkeypatch, repo, verify=_valid_user)

    response = client.post(
        "/api/v1/vendors",
        headers={"Authorization": "Bearer unknown"},
        json={
            "business_name": "LUIPHYX Stores",
            "business_phone": "+2348000000000",
            "business_address": "Ilorin, Kwara State",
        },
    )
    assert response.status_code == 201
    assert response.json()["data"]["business_name"] == "LUIPHYX Stores"
    assert repo.profiles[NO_PROFILE_ID]["role"] == "vendor"
    assert repo.profiles[NO_PROFILE_ID]["full_name"] == "New Vendor"
    assert repo.vendors[NO_PROFILE_ID]["business_name"] == "LUIPHYX Stores"
    assert repo.audit and repo.audit[0].action == "vendor.registered"


def test_vendor_registration_requires_a_name_for_a_new_profile(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def nameless(token: str, **_: Any) -> AuthUser:
        return AuthUser(
            id=NO_PROFILE_ID, email="new@example.com", full_name=None, role="authenticated"
        )

    repo = FakeRepository()
    _configure(monkeypatch, repo, verify=nameless)
    response = client.post(
        "/api/v1/vendors",
        headers={"Authorization": "Bearer unknown"},
        json={"business_name": "LUIPHYX Stores"},
    )
    assert response.status_code == 400
    assert NO_PROFILE_ID not in repo.profiles


def test_vendor_registration_twice_is_409(monkeypatch: pytest.MonkeyPatch) -> None:
    repo = FakeRepository(
        {VENDOR_PROFILE_ID: _vendor_profile()}, {VENDOR_PROFILE_ID: _vendor_row()}
    )
    _configure(monkeypatch, repo, verify=_valid_user)
    response = client.post(
        "/api/v1/vendors",
        headers={"Authorization": "Bearer valid"},
        json={"business_name": "Second shop"},
    )
    assert response.status_code == 409


def test_vendor_registration_requires_a_token(monkeypatch: pytest.MonkeyPatch) -> None:
    repo = FakeRepository()
    _configure(monkeypatch, repo, verify=_valid_user)
    response = client.post("/api/v1/vendors", json={"business_name": "LUIPHYX Stores"})
    assert response.status_code == 401


def test_vendor_registration_rejects_a_blank_business_name(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo = FakeRepository()
    _configure(monkeypatch, repo, verify=_valid_user)
    response = client.post(
        "/api/v1/vendors",
        headers={"Authorization": "Bearer unknown"},
        json={"business_name": "   "},
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_riders_cannot_register_a_vendor_business(monkeypatch: pytest.MonkeyPatch) -> None:
    rider_profile = {
        "id": RIDER_PROFILE_ID,
        "full_name": "Rider One",
        "email": "rider@example.com",
        "role": "rider",
        "preferred_language": "en",
        "is_active": True,
    }
    repo = FakeRepository({RIDER_PROFILE_ID: rider_profile})
    _configure(monkeypatch, repo, verify=_valid_user)
    response = client.post(
        "/api/v1/vendors",
        headers={"Authorization": "Bearer rider"},
        json={"business_name": "Not allowed"},
    )
    assert response.status_code == 403


def _run(coro: Any) -> Any:
    """Run one coroutine without pytest-asyncio (not a dependency of this project)."""
    import asyncio

    return asyncio.run(coro)

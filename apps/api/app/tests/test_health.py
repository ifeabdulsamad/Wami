"""Health endpoint tests."""

import asyncio

import pytest
from fastapi.testclient import TestClient

from app.api.v1.endpoints import health as health_endpoint
from app.infra import supabase as supabase_probe
from app.main import app

client = TestClient(app)


class _Settings:
    """Minimal stand-in for Settings so tests never read a real .env file."""

    app_name = "Wami AI"
    app_version = "0.1.0"
    app_env = "test"
    supabase_url: str | None = "https://example.supabase.co"
    supabase_service_role_key: str | None = "not-a-real-key"

    def __init__(self, configured: bool) -> None:
        self.database_configured = configured


def test_health_returns_success_envelope() -> None:
    response = client.get("/api/v1/health")

    assert response.status_code == 200
    body = response.json()

    assert set(body) == {"success", "message", "data", "meta"}
    assert body["success"] is True
    assert isinstance(body["message"], str) and body["message"]
    assert body["meta"] is None

    data = body["data"]
    assert data["status"] == "ok"
    assert data["service"] == "wami-api"
    assert data["version"]
    assert data["environment"]
    assert data["timestamp"].endswith("Z") or "+00:00" in data["timestamp"]
    assert data["dependencies"]["database"] in {"ready", "not_configured", "unavailable"}


def test_health_does_not_leak_configuration() -> None:
    response = client.get("/api/v1/health")
    raw = response.text.lower()

    for forbidden in ("service_role", "jwt_secret", "api_key", "password", "pepper"):
        assert forbidden not in raw


def test_health_is_public() -> None:
    response = client.get("/api/v1/health", headers={"Authorization": ""})
    assert response.status_code == 200


@pytest.mark.parametrize(
    ("configured", "probe_result", "expected"),
    [
        (False, False, "not_configured"),
        (True, True, "ready"),
        (True, False, "unavailable"),
    ],
)
def test_health_reports_database_state(
    monkeypatch: pytest.MonkeyPatch,
    configured: bool,
    probe_result: bool,
    expected: str,
) -> None:
    async def fake_probe(base_url: str | None, api_key: str | None) -> bool:
        return probe_result

    monkeypatch.setattr(health_endpoint, "get_settings", lambda: _Settings(configured))
    monkeypatch.setattr(health_endpoint, "database_ready", fake_probe)

    body = client.get("/api/v1/health").json()
    assert body["data"]["dependencies"]["database"] == expected


def test_health_skips_probe_when_credentials_missing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def fake_probe(base_url: str | None, api_key: str | None) -> bool:
        raise AssertionError("probe must not run without credentials")

    monkeypatch.setattr(health_endpoint, "get_settings", lambda: _Settings(False))
    monkeypatch.setattr(health_endpoint, "database_ready", fake_probe)

    body = client.get("/api/v1/health").json()
    assert body["data"]["dependencies"]["database"] == "not_configured"


def test_health_stays_200_when_probe_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    async def exploding_probe(base_url: str | None, api_key: str | None) -> bool:
        raise RuntimeError("probe bug")

    monkeypatch.setattr(health_endpoint, "get_settings", lambda: _Settings(True))
    monkeypatch.setattr(health_endpoint, "database_ready", exploding_probe)

    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json()["data"]["dependencies"]["database"] == "unavailable"


def test_probe_returns_false_without_credentials() -> None:
    assert asyncio.run(supabase_probe.database_ready(None, "key")) is False
    assert asyncio.run(supabase_probe.database_ready("https://example.supabase.co", None)) is False


def test_probe_returns_false_for_unreachable_host() -> None:
    supabase_probe.clear_cache()
    assert asyncio.run(supabase_probe.database_ready("http://127.0.0.1:9", "key")) is False


def test_root_points_at_health() -> None:
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["health"] == "/api/v1/health"


def test_unknown_route_is_404() -> None:
    response = client.get("/api/v1/does-not-exist")
    assert response.status_code == 404

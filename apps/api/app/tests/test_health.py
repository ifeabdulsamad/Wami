"""Health endpoint tests."""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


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


def test_root_points_at_health() -> None:
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["health"] == "/api/v1/health"


def test_unknown_route_is_404() -> None:
    response = client.get("/api/v1/does-not-exist")
    assert response.status_code == 404

"""POST /api/v1/addresses/extract over the HTTP surface.

The provider is scripted through the same fake adapter the domain tests use; nothing here
touches the network or the database.
"""

from __future__ import annotations

import json

import pytest
from fastapi.testclient import TestClient

from app.api.deps import VendorContext, get_current_vendor
from app.core.config import Settings, get_settings
from app.integrations.llm.base import (
    LLMAuthenticationError,
    LLMProviderUnavailableError,
    LLMRateLimitError,
)
from app.integrations.llm.providers.fake import FakeLLMProvider
from app.main import create_app

MESSAGE = "my house dey behind the filling station for Tanke"

EXTRACTION = {
    "language": "pcm",
    "original_text": "house behind filling station tanke",  # the model's own rewrite
    "structured_address": {
        "state": None,
        "city": "Ilorin",
        "neighbourhood": "Tanke",
        "street": None,
        "landmarks": [
            {"name": "filling station", "type": "fuel_station", "relationship": "behind"}
        ],
        "directions": ["behind the filling station"],
    },
    "missing_information": ["which filling station"],
    "requires_clarification": True,
    "confidence": 0.82,
}

VENDOR = VendorContext(
    profile={"id": "00000000-0000-0000-0000-000000000001", "role": "vendor"},
    vendor={"id": "00000000-0000-0000-0000-000000000002"},
)


def _client(monkeypatch: pytest.MonkeyPatch, provider: object) -> TestClient:
    import app.api.v1.endpoints.addresses as addresses_module

    monkeypatch.setattr(
        addresses_module, "build_llm_provider", lambda settings: provider
    )
    application = create_app()
    application.dependency_overrides[get_current_vendor] = lambda: VENDOR
    application.dependency_overrides[get_settings] = lambda: Settings(llm_provider="deepseek")
    return TestClient(application)


def test_extraction_returns_the_envelope_and_no_coordinates(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    provider = FakeLLMProvider([json.dumps(EXTRACTION)])
    client = _client(monkeypatch, provider)

    response = client.post("/api/v1/addresses/extract", json={"message": MESSAGE})

    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    data = body["data"]
    assert data["language"] == "pcm"
    assert data["structured_address"]["neighbourhood"] == "Tanke"
    assert data["searchable"] is True
    assert data["provider"] == "fake"
    assert data["prompt_version"]
    assert data["repair_attempts"] == 0
    serialised = json.dumps(body).lower()
    for forbidden in ("latitude", "longitude", "\"lat\"", "\"lng\"", "coordinates"):
        assert forbidden not in serialised


def test_the_model_copy_is_replaced_by_the_actual_message(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    provider = FakeLLMProvider([json.dumps(EXTRACTION)])
    client = _client(monkeypatch, provider)

    response = client.post("/api/v1/addresses/extract", json={"message": MESSAGE})

    assert response.json()["data"]["original_text"] == MESSAGE


def test_an_empty_message_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    client = _client(monkeypatch, FakeLLMProvider([]))

    response = client.post("/api/v1/addresses/extract", json={"message": ""})

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_a_missing_provider_is_a_503(monkeypatch: pytest.MonkeyPatch) -> None:
    client = _client(monkeypatch, FakeLLMProvider([LLMProviderUnavailableError("down")]))

    response = client.post("/api/v1/addresses/extract", json={"message": MESSAGE})

    assert response.status_code == 503
    assert response.json()["success"] is False
    assert "unavailable" in response.json()["message"].lower()


def test_a_rate_limit_is_a_429(monkeypatch: pytest.MonkeyPatch) -> None:
    client = _client(monkeypatch, FakeLLMProvider([LLMRateLimitError("busy")]))

    response = client.post("/api/v1/addresses/extract", json={"message": MESSAGE})

    assert response.status_code == 429
    assert response.json()["error"]["code"] == "RATE_LIMIT_EXCEEDED"


def test_bad_credentials_do_not_leak_into_the_message(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client = _client(monkeypatch, FakeLLMProvider([LLMAuthenticationError("key rejected")]))

    response = client.post("/api/v1/addresses/extract", json={"message": MESSAGE})

    assert response.status_code == 503
    assert "key rejected" not in response.json()["message"]


def test_unconfigured_provider_raises_a_clear_503(monkeypatch: pytest.MonkeyPatch) -> None:
    import app.api.v1.endpoints.addresses as addresses_module
    from app.integrations.llm.registry import build_llm_provider

    monkeypatch.setattr(addresses_module, "build_llm_provider", build_llm_provider)
    application = create_app()
    application.dependency_overrides[get_current_vendor] = lambda: VENDOR
    application.dependency_overrides[get_settings] = lambda: Settings(llm_provider="")
    client = TestClient(application)

    response = client.post("/api/v1/addresses/extract", json={"message": MESSAGE})

    assert response.status_code == 503
    assert "No language model provider is configured" in response.json()["message"]


def test_the_endpoint_requires_a_caller(monkeypatch: pytest.MonkeyPatch) -> None:
    """With the development bypass off and no token, the endpoint refuses the call.

    The local .env turns the bypass on, so the settings source and the repository
    dependency are both replaced here rather than relying on the environment.
    """
    import app.api.deps as deps_module
    from app.api.deps import get_repository

    monkeypatch.setattr(deps_module, "get_settings", lambda: Settings(dev_auth_bypass=False))
    application = create_app()
    application.dependency_overrides[get_repository] = lambda: object()
    client = TestClient(application)

    response = client.post("/api/v1/addresses/extract", json={"message": MESSAGE})

    assert response.status_code == 401
    assert response.json()["success"] is False

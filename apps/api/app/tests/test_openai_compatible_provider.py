"""The OpenAI-compatible adapter, exercised over a mocked HTTP transport.

No network. The mock answers with real response envelopes, so status handling, retry
limits and payload shape are tested against the same code path a live call takes.
"""

from __future__ import annotations

import asyncio
import json

import httpx
import pytest

from app.domain.location_extraction import AddressExtraction
from app.integrations.llm.base import (
    LLMAuthenticationError,
    LLMMessage,
    LLMProviderUnavailableError,
    LLMRateLimitError,
    LLMTimeoutError,
    StructuredLLMResponse,
)
from app.integrations.llm.providers.deepseek import DeepSeekProvider

MESSAGES = [LLMMessage(role="system", content="rules"), LLMMessage(role="user", content="hi")]

VALID = {
    "language": "pcm",
    "original_text": "my house dey behind the filling station for Tanke",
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


def _envelope(content: str) -> dict[str, object]:
    return {
        "id": "chatcmpl-1",
        "model": "deepseek-flash",
        "choices": [{"index": 0, "message": {"role": "assistant", "content": content}}],
        "usage": {"prompt_tokens": 100, "completion_tokens": 40, "total_tokens": 140},
    }


def _provider(
    handler: object,
    *,
    max_retries: int = 2,
) -> tuple[DeepSeekProvider, list[float]]:
    sleeps: list[float] = []

    async def no_sleep(seconds: float) -> None:
        sleeps.append(seconds)

    transport = httpx.MockTransport(handler)  # type: ignore[arg-type]
    provider = DeepSeekProvider(
        api_key="test-key",
        base_url="https://api.deepseek.com",
        model="deepseek-flash",
        max_retries=max_retries,
        transport=transport,
        sleep=no_sleep,
    )
    return provider, sleeps


def _structured(provider: DeepSeekProvider) -> StructuredLLMResponse[AddressExtraction]:
    return asyncio.run(provider.generate_structured(MESSAGES, AddressExtraction))


def test_successful_call_returns_usage_and_model() -> None:
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(200, json=_envelope(json.dumps(VALID)))

    provider, sleeps = _provider(handler)
    result = _structured(provider)

    assert result.provider == "deepseek"
    assert result.model == "deepseek-flash"
    assert result.usage.total_tokens == 140
    assert result.repair_attempts == 0
    assert sleeps == []
    assert len(requests) == 1

    sent = requests[0]
    assert str(sent.url) == "https://api.deepseek.com/chat/completions"
    assert sent.headers["authorization"] == "Bearer test-key"
    body = json.loads(sent.content)
    assert body["model"] == "deepseek-flash"
    assert body["response_format"] == {"type": "json_object"}
    assert body["stream"] is False
    assert [m["role"] for m in body["messages"]] == ["system", "user"]


def test_bad_key_is_a_credential_error_and_is_not_retried() -> None:
    calls: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(1)
        return httpx.Response(401, json={"error": {"message": "invalid key"}})

    provider, _ = _provider(handler)

    with pytest.raises(LLMAuthenticationError):
        _structured(provider)

    assert len(calls) == 1


def test_rate_limit_is_retried_then_reported_with_retry_after() -> None:
    calls: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(1)
        return httpx.Response(429, headers={"retry-after": "1"}, json={})

    provider, sleeps = _provider(handler, max_retries=2)

    with pytest.raises(LLMRateLimitError) as exc:
        _structured(provider)

    assert len(calls) == 3
    assert exc.value.retry_after_s == 1.0
    assert sleeps == [1.0, 1.0]


def test_rate_limit_then_success_recovers() -> None:
    responses = [
        httpx.Response(429, json={}),
        httpx.Response(200, json=_envelope(json.dumps(VALID))),
    ]

    def handler(request: httpx.Request) -> httpx.Response:
        return responses.pop(0)

    provider, sleeps = _provider(handler)
    result = _structured(provider)

    assert result.data.structured_address.neighbourhood == "Tanke"
    assert len(sleeps) == 1


def test_server_error_is_retried_and_then_raises_unavailable() -> None:
    calls: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(1)
        return httpx.Response(503, text="upstream down")

    provider, sleeps = _provider(handler, max_retries=2)

    with pytest.raises(LLMProviderUnavailableError):
        _structured(provider)

    assert len(calls) == 3
    assert len(sleeps) == 2


def test_timeout_is_normalised() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("too slow", request=request)

    provider, sleeps = _provider(handler)

    with pytest.raises(LLMTimeoutError):
        _structured(provider)

    assert sleeps == []


def test_connection_failure_is_retried_then_unavailable() -> None:
    calls: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(1)
        raise httpx.ConnectError("no route", request=request)

    provider, sleeps = _provider(handler, max_retries=2)

    with pytest.raises(LLMProviderUnavailableError):
        _structured(provider)

    assert len(calls) == 3
    assert len(sleeps) == 2


def test_a_transient_connection_failure_recovers() -> None:
    attempts: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        attempts.append(1)
        if len(attempts) == 1:
            raise httpx.ConnectError("dns hiccup", request=request)
        return httpx.Response(200, json=_envelope(json.dumps(VALID)))

    provider, sleeps = _provider(handler)
    result = _structured(provider)

    assert result.data.structured_address.city == "Ilorin"
    assert len(attempts) == 2
    assert len(sleeps) == 1


def test_non_json_envelope_is_unavailable() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, text="<html>gateway</html>")

    provider, _ = _provider(handler)

    with pytest.raises(LLMProviderUnavailableError):
        _structured(provider)


def test_missing_choices_is_unavailable() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"model": "deepseek-flash"})

    provider, _ = _provider(handler)

    with pytest.raises(LLMProviderUnavailableError):
        _structured(provider)


def test_content_parts_are_joined() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        payload = {
            "model": "deepseek-flash",
            "choices": [
                {
                    "message": {
                        "content": [{"type": "text", "text": json.dumps(VALID)}],
                    }
                }
            ],
        }
        return httpx.Response(200, json=payload)

    provider, _ = _provider(handler)
    result = _structured(provider)

    assert result.data.structured_address.city == "Ilorin"


def test_the_api_key_never_appears_in_the_error_text() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(401, json={})

    provider, _ = _provider(handler)

    with pytest.raises(LLMAuthenticationError) as exc:
        _structured(provider)

    assert "test-key" not in str(exc.value)


def test_empty_key_is_refused_at_construction() -> None:
    with pytest.raises(LLMAuthenticationError):
        DeepSeekProvider(api_key="", model="deepseek-flash")

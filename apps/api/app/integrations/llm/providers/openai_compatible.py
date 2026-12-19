"""OpenAI-compatible chat completions adapter.

One implementation covers any provider that speaks ``POST /chat/completions`` with a
bearer key: DeepSeek today, a hosted Awarri endpoint when its credentials arrive, and
anything else approved later. Provider-specific defaults live in thin subclasses.

Retries are bounded and only cover what is safe to retry: ``429`` and ``5xx``, at most
``max_retries`` times, with exponential backoff and a little jitter. A ``401`` is never
retried; a bad key will not fix itself.
"""

from __future__ import annotations

import asyncio
import random
import time
from collections.abc import Awaitable, Callable

import httpx

from app.integrations.llm.base import (
    LLMAuthenticationError,
    LLMMessage,
    LLMProvider,
    LLMProviderUnavailableError,
    LLMRateLimitError,
    LLMTimeoutError,
    RawCompletion,
    token_counts_from,
)

DEFAULT_MAX_RETRIES = 2
BACKOFF_BASE_SECONDS = 0.6
BACKOFF_CAP_SECONDS = 6.0

SleepFn = Callable[[float], Awaitable[None]]


class OpenAICompatibleProvider(LLMProvider):
    """Chat completions over HTTP. Subclasses set ``name`` and defaults."""

    name = "openai_compatible"
    default_base_url = ""
    default_model = ""

    def __init__(
        self,
        *,
        api_key: str,
        base_url: str | None = None,
        model: str | None = None,
        timeout_s: float = 30.0,
        max_retries: int = DEFAULT_MAX_RETRIES,
        max_tokens: int | None = None,
        transport: httpx.AsyncBaseTransport | None = None,
        sleep: SleepFn | None = None,
    ) -> None:
        if not api_key:
            raise LLMAuthenticationError(f"{self.name} requires an API key")
        base = (base_url or self.default_base_url or "").strip().rstrip("/")
        if not base:
            raise LLMProviderUnavailableError(f"{self.name} requires a base URL")
        self.model = (model or self.default_model or "").strip()
        if not self.model:
            raise LLMProviderUnavailableError(f"{self.name} requires a model name")
        self._api_key = api_key
        self._base_url = base
        self._default_timeout = timeout_s
        self._max_retries = max(0, max_retries)
        self._max_tokens = max_tokens
        self._transport = transport
        self._sleep: SleepFn = sleep or asyncio.sleep

    @property
    def endpoint(self) -> str:
        return f"{self._base_url}/chat/completions"

    def _payload(
        self, messages: list[LLMMessage], *, json_mode: bool, temperature: float
    ) -> dict[str, object]:
        payload: dict[str, object] = {
            "model": self.model,
            "messages": [{"role": m.role, "content": m.content} for m in messages],
            "temperature": temperature,
            "stream": False,
        }
        if json_mode:
            payload["response_format"] = {"type": "json_object"}
        if self._max_tokens is not None:
            payload["max_tokens"] = self._max_tokens
        return payload

    def _backoff(self, attempt: int, retry_after: float | None) -> float:
        if retry_after is not None:
            return max(0.0, min(retry_after, BACKOFF_CAP_SECONDS))
        base = min(BACKOFF_BASE_SECONDS * (2**attempt), BACKOFF_CAP_SECONDS)
        return base + random.uniform(0, 0.2)

    async def _completion(
        self,
        messages: list[LLMMessage],
        *,
        json_mode: bool,
        temperature: float,
        timeout_s: float,
    ) -> RawCompletion:
        payload = self._payload(messages, json_mode=json_mode, temperature=temperature)
        headers = {
            "Authorization": f"Bearer {self._api_key}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        }
        timeout = timeout_s or self._default_timeout
        attempt = 0

        async with httpx.AsyncClient(timeout=timeout, transport=self._transport) as client:
            while True:
                started = time.perf_counter()
                try:
                    response = await client.post(self.endpoint, json=payload, headers=headers)
                except httpx.TimeoutException:
                    # A retry would double the wait the customer already sat through.
                    raise LLMTimeoutError(
                        f"{self.name} did not answer within {timeout:.0f}s"
                    ) from None
                except httpx.ConnectError:
                    # Flaky DNS is common here; one short retry is worth it.
                    if attempt < self._max_retries:
                        await self._sleep(self._backoff(attempt, None))
                        attempt += 1
                        continue
                    raise LLMProviderUnavailableError(
                        f"{self.name} could not be reached"
                    ) from None
                except httpx.HTTPError:
                    raise LLMProviderUnavailableError(
                        f"{self.name} could not be reached"
                    ) from None
                latency_ms = int((time.perf_counter() - started) * 1000)

                if response.status_code in (200, 201):
                    return self._parse(response, latency_ms)

                retry_after = _retry_after_seconds(response.headers.get("retry-after"))

                if response.status_code in (401, 403):
                    raise LLMAuthenticationError(
                        f"{self.name} rejected the configured credentials "
                        f"(HTTP {response.status_code})"
                    )

                if response.status_code == 429:
                    if attempt < self._max_retries:
                        await self._sleep(self._backoff(attempt, retry_after))
                        attempt += 1
                        continue
                    raise LLMRateLimitError(
                        f"{self.name} is rate limiting this account", retry_after_s=retry_after
                    )

                if response.status_code >= 500:
                    if attempt < self._max_retries:
                        await self._sleep(self._backoff(attempt, retry_after))
                        attempt += 1
                        continue
                    raise LLMProviderUnavailableError(
                        f"{self.name} answered HTTP {response.status_code}"
                    )

                raise LLMProviderUnavailableError(
                    f"{self.name} answered HTTP {response.status_code}"
                )

    def _parse(self, response: httpx.Response, latency_ms: int) -> RawCompletion:
        try:
            body = response.json()
        except ValueError:
            raise LLMProviderUnavailableError(f"{self.name} returned a non-JSON envelope") from None
        if not isinstance(body, dict):
            raise LLMProviderUnavailableError(f"{self.name} returned an unexpected envelope")

        choices = body.get("choices")
        if not isinstance(choices, list) or not choices:
            raise LLMProviderUnavailableError(f"{self.name} returned no choices")
        first = choices[0] if isinstance(choices[0], dict) else {}
        message = first.get("message") if isinstance(first, dict) else None
        content = message.get("content") if isinstance(message, dict) else None

        if isinstance(content, list):
            # Some OpenAI-compatible servers return content parts.
            parts = [
                part.get("text", "") for part in content if isinstance(part, dict)
            ]
            content = "".join(str(part) for part in parts)
        if not isinstance(content, str):
            raise LLMProviderUnavailableError(f"{self.name} returned a message without text")

        return RawCompletion(
            text=content,
            provider=self.name,
            model=str(body.get("model") or self.model),
            latency_ms=latency_ms,
            usage=token_counts_from(body.get("usage")),
        )


def _retry_after_seconds(header: str | None) -> float | None:
    if not header:
        return None
    try:
        value = float(header)
    except ValueError:
        return None
    return value if value >= 0 else None

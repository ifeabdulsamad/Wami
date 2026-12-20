"""Provider-agnostic language model interface.

ADR-002 defines the contract:

* ``generate_structured(messages, response_model, temperature, timeout_s)`` returns a
  validated instance of ``response_model`` plus raw text, usage and latency.
* ``generate_text(messages, language, timeout_s)`` returns plain text.
* Provider failures arrive as the normalised exceptions below, never as ``httpx`` or
  vendor-specific errors.

Subclasses implement ``_completion``: one HTTP round trip that returns raw text. JSON
parsing, validation and the single bounded repair retry live here so every provider gets
the same treatment.
"""

from __future__ import annotations

import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Literal, TypeVar

from pydantic import BaseModel

from app.integrations.llm.validation import SchemaProblem, build_repair_messages, parse_structured

ModelT = TypeVar("ModelT", bound=BaseModel)

Role = Literal["system", "user", "assistant"]

DEFAULT_TEMPERATURE = 0.1
DEFAULT_TEXT_TEMPERATURE = 0.2
DEFAULT_TIMEOUT_SECONDS = 30.0
MAX_REPAIR_ATTEMPTS = 1


# ---------------------------------------------------------------------------
# Normalised errors
# ---------------------------------------------------------------------------


class LLMError(RuntimeError):
    """Base class for every provider failure. ``code`` is safe to store in ai_events."""

    code = "llm_error"


class LLMAuthenticationError(LLMError):
    """The provider rejected our credentials."""

    code = "llm_authentication_error"


class LLMRateLimitError(LLMError):
    """The provider is rate limiting us and the retries did not clear."""

    code = "llm_rate_limited"

    def __init__(self, message: str, retry_after_s: float | None = None) -> None:
        super().__init__(message)
        self.retry_after_s = retry_after_s


class LLMTimeoutError(LLMError):
    """The provider did not answer inside the timeout."""

    code = "llm_timeout"


class LLMSchemaValidationError(LLMError):
    """The provider answered, but not with an object that fits the schema."""

    code = "llm_schema_error"

    def __init__(self, message: str, problem: str | None = None) -> None:
        super().__init__(message)
        self.problem = problem or message


class LLMProviderUnavailableError(LLMError):
    """The provider could not be reached or answered with an unusable error."""

    code = "llm_unavailable"


# ---------------------------------------------------------------------------
# Data transfer objects
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class LLMMessage:
    role: Role
    content: str


@dataclass(frozen=True)
class LLMUsage:
    prompt_tokens: int | None = None
    completion_tokens: int | None = None
    total_tokens: int | None = None

    def merged_with(self, other: LLMUsage) -> LLMUsage:
        """Sum two usage records, treating a missing count as unknown rather than zero."""

        def add(first: int | None, second: int | None) -> int | None:
            if first is None or second is None:
                return None
            return first + second

        return LLMUsage(
            prompt_tokens=add(self.prompt_tokens, other.prompt_tokens),
            completion_tokens=add(self.completion_tokens, other.completion_tokens),
            total_tokens=add(self.total_tokens, other.total_tokens),
        )


@dataclass(frozen=True)
class RawCompletion:
    """What a provider returns from one HTTP call, before any validation."""

    text: str
    provider: str
    model: str
    latency_ms: int
    usage: LLMUsage = field(default_factory=LLMUsage)


@dataclass(frozen=True)
class StructuredLLMResponse[ModelT]:
    data: ModelT
    raw_text: str
    provider: str
    model: str
    latency_ms: int
    usage: LLMUsage
    repair_attempts: int = 0
    # Why the first answer was rejected, when a repair was needed. Useful for tuning the
    # prompt: a recurring problem here is a prompt bug, not a model bug.
    first_problem: str | None = None


@dataclass(frozen=True)
class LLMTextResponse:
    text: str
    provider: str
    model: str
    latency_ms: int
    usage: LLMUsage


# ---------------------------------------------------------------------------
# Interface
# ---------------------------------------------------------------------------


class LLMProvider(ABC):
    """Base class. Subclasses only implement ``_completion``."""

    name: str = "unknown"
    model: str = "unknown"

    @abstractmethod
    async def _completion(
        self,
        messages: list[LLMMessage],
        *,
        json_mode: bool,
        temperature: float,
        timeout_s: float,
    ) -> RawCompletion:
        """One call to the provider returning raw text, or raise a normalised ``LLMError``."""

    async def generate_structured(
        self,
        messages: list[LLMMessage],
        response_model: type[ModelT],
        *,
        temperature: float = DEFAULT_TEMPERATURE,
        timeout_s: float = DEFAULT_TIMEOUT_SECONDS,
    ) -> StructuredLLMResponse[ModelT]:
        """Return a validated ``response_model``, with one bounded repair retry.

        The retry exists because strict ``json_schema`` enforcement is not guaranteed by
        every endpoint (ADR-002). It is capped at one so a model that cannot produce the
        shape fails fast instead of burning the conversation.
        """
        raw = await self._completion(
            messages, json_mode=True, temperature=temperature, timeout_s=timeout_s
        )
        problem: str = ""
        try:
            data = parse_structured(raw.text, response_model)
            return StructuredLLMResponse(
                data=data,
                raw_text=raw.text,
                provider=raw.provider,
                model=raw.model,
                latency_ms=raw.latency_ms,
                usage=raw.usage,
            )
        except SchemaProblem as error:
            # The name is deleted when the except block ends, so copy it out.
            problem = str(error)

        if MAX_REPAIR_ATTEMPTS < 1:
            raise LLMSchemaValidationError(
                f"{self.name} returned output that failed validation: {problem}",
                problem=problem,
            )

        repaired = await self._completion(
            build_repair_messages(list(messages), raw.text, problem),
            json_mode=True,
            temperature=0.0,
            timeout_s=timeout_s,
        )
        try:
            data = parse_structured(repaired.text, response_model)
        except SchemaProblem as second_problem:
            raise LLMSchemaValidationError(
                f"{self.name} returned output that failed validation after one repair: "
                f"{second_problem}",
                problem=str(second_problem),
            ) from None

        return StructuredLLMResponse(
            data=data,
            raw_text=repaired.text,
            provider=repaired.provider,
            model=repaired.model,
            latency_ms=raw.latency_ms + repaired.latency_ms,
            usage=raw.usage.merged_with(repaired.usage),
            repair_attempts=1,
            first_problem=problem,
        )

    async def generate_text(
        self,
        messages: list[LLMMessage],
        *,
        temperature: float = DEFAULT_TEXT_TEMPERATURE,
        timeout_s: float = DEFAULT_TIMEOUT_SECONDS,
    ) -> LLMTextResponse:
        """Plain text completion. Used for replies that carry no structured fields."""
        started = time.perf_counter()
        raw = await self._completion(
            messages, json_mode=False, temperature=temperature, timeout_s=timeout_s
        )
        elapsed_ms = int((time.perf_counter() - started) * 1000)
        return LLMTextResponse(
            text=raw.text.strip(),
            provider=raw.provider,
            model=raw.model,
            latency_ms=raw.latency_ms or elapsed_ms,
            usage=raw.usage,
        )


def token_counts_from(usage: Any) -> LLMUsage:
    """Read OpenAI-compatible usage blocks, tolerating missing or odd values."""
    if not isinstance(usage, dict):
        return LLMUsage()

    def as_int(value: Any) -> int | None:
        return value if isinstance(value, int) and value >= 0 else None

    return LLMUsage(
        prompt_tokens=as_int(usage.get("prompt_tokens")),
        completion_tokens=as_int(usage.get("completion_tokens")),
        total_tokens=as_int(usage.get("total_tokens")),
    )

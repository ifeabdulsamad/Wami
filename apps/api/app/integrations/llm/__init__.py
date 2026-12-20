"""Typed language model providers.

Business logic talks to this package and never to a vendor SDK. The contract is the one
in ``Docs/ARCHITECTURE_DECISIONS.md`` ADR-002: ``generate_structured`` returns a validated
Pydantic object, ``generate_text`` returns plain text, and provider failures arrive as
normalised exceptions the caller can decide about.

Structured output is never assumed to be enforced by the provider. The raw text is parsed
and validated here, with at most one bounded repair retry.
"""

from app.integrations.llm.base import (
    LLMAuthenticationError,
    LLMError,
    LLMMessage,
    LLMProvider,
    LLMProviderUnavailableError,
    LLMRateLimitError,
    LLMSchemaValidationError,
    LLMTextResponse,
    LLMTimeoutError,
    LLMUsage,
    RawCompletion,
    StructuredLLMResponse,
)
from app.integrations.llm.validation import build_repair_messages, parse_structured

__all__ = [
    "LLMAuthenticationError",
    "LLMError",
    "LLMMessage",
    "LLMProvider",
    "LLMProviderUnavailableError",
    "LLMRateLimitError",
    "LLMSchemaValidationError",
    "LLMTextResponse",
    "LLMTimeoutError",
    "LLMUsage",
    "RawCompletion",
    "StructuredLLMResponse",
    "build_repair_messages",
    "parse_structured",
]

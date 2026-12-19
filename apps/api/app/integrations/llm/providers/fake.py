"""Deterministic test stub for the LLM interface.

Scripted answers, no network. It implements the same ``_completion`` seam as the real
adapters, so JSON parsing, validation and the one-shot repair retry are exercised by
tests exactly as they are in production. The registry refuses to build it outside
development and test runs.
"""

from __future__ import annotations

import json
from collections.abc import Sequence
from typing import Any

from app.integrations.llm.base import (
    LLMMessage,
    LLMProvider,
    LLMProviderUnavailableError,
    RawCompletion,
    token_counts_from,
)


class FakeLLMProvider(LLMProvider):
    """Answers from a script. Each entry is raw text, a dict (dumped to JSON), or an
    exception instance to raise."""

    name = "fake"

    def __init__(
        self,
        responses: Sequence[str | dict[str, Any] | BaseException] = (),
        *,
        model: str = "fake-model",
        fail_when_exhausted: bool = True,
    ) -> None:
        self.model = model
        self._responses = list(responses)
        self._fail_when_exhausted = fail_when_exhausted
        self.calls: list[list[LLMMessage]] = []

    async def _completion(
        self,
        messages: list[LLMMessage],
        *,
        json_mode: bool,
        temperature: float,
        timeout_s: float,
    ) -> RawCompletion:
        self.calls.append(list(messages))
        if not self._responses:
            if self._fail_when_exhausted:
                raise LLMProviderUnavailableError("fake provider ran out of scripted answers")
            return RawCompletion(
                text="{}", provider=self.name, model=self.model, latency_ms=0
            )

        entry = self._responses.pop(0)
        if isinstance(entry, BaseException):
            raise entry

        text = entry if isinstance(entry, str) else json.dumps(entry)
        return RawCompletion(
            text=text,
            provider=self.name,
            model=self.model,
            latency_ms=1,
            usage=token_counts_from(
                {"prompt_tokens": 10, "completion_tokens": 20, "total_tokens": 30}
            ),
        )

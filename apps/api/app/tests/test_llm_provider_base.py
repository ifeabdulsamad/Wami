"""Provider base class: validation and the one bounded repair retry."""

from __future__ import annotations

import asyncio
import json
from typing import Any

import pytest

from app.domain.location_extraction import AddressExtraction
from app.integrations.llm.base import (
    LLMMessage,
    LLMProviderUnavailableError,
    LLMSchemaValidationError,
    LLMUsage,
    StructuredLLMResponse,
)
from app.integrations.llm.providers.fake import FakeLLMProvider

MESSAGES = [LLMMessage(role="system", content="rules")]

VALID_ADDRESS: dict[str, Any] = {
    "state": None,
    "city": "Ilorin",
    "neighbourhood": None,
    "street": None,
    "landmarks": [{"name": "old market", "type": "market", "relationship": "close_to"}],
    "directions": [],
}

VALID: dict[str, Any] = {
    "language": "en",
    "original_text": "my house is close to the old market",
    "structured_address": VALID_ADDRESS,
    "missing_information": [],
    "requires_clarification": False,
    "confidence": 0.6,
}


def _run(provider: FakeLLMProvider) -> StructuredLLMResponse[AddressExtraction]:
    return asyncio.run(provider.generate_structured(MESSAGES, AddressExtraction))


def test_valid_first_answer_needs_no_repair() -> None:
    provider = FakeLLMProvider([json.dumps(VALID)])

    result = _run(provider)

    assert isinstance(result.data, AddressExtraction)
    assert result.repair_attempts == 0
    assert result.usage.total_tokens == 30
    assert len(provider.calls) == 1


def test_a_fenced_answer_is_accepted_without_repair() -> None:
    provider = FakeLLMProvider(["```json\n" + json.dumps(VALID) + "\n```"])

    result = _run(provider)

    assert result.repair_attempts == 0


def test_one_repair_retry_recovers_a_bad_answer() -> None:
    provider = FakeLLMProvider(["I think the house is in Tanke.", json.dumps(VALID)])

    result = _run(provider)

    assert result.repair_attempts == 1
    assert result.usage.total_tokens == 60
    assert len(provider.calls) == 2
    repair_request = provider.calls[1]
    assert repair_request[-2].role == "assistant"
    assert repair_request[-2].content == "I think the house is in Tanke."
    assert "not valid JSON" in repair_request[-1].content


def test_repair_uses_zero_temperature() -> None:
    seen: list[float] = []

    class RecordingProvider(FakeLLMProvider):
        async def _completion(self, messages, *, json_mode, temperature, timeout_s):  # type: ignore[no-untyped-def]
            seen.append(temperature)
            return await super()._completion(
                messages, json_mode=json_mode, temperature=temperature, timeout_s=timeout_s
            )

    provider = RecordingProvider(["not json", json.dumps(VALID)])
    _run(provider)

    assert seen == [0.1, 0.0]


def test_second_failure_raises_a_normalised_error() -> None:
    provider = FakeLLMProvider(["not json", "still not json"])

    with pytest.raises(LLMSchemaValidationError) as exc:
        _run(provider)

    assert exc.value.code == "llm_schema_error"
    assert "after one repair" in str(exc.value)
    assert "not valid JSON" in exc.value.problem


def test_coordinates_in_model_output_fail_validation() -> None:
    with_coords = dict(VALID)
    with_coords["structured_address"] = {
        **VALID_ADDRESS,
        "latitude": 8.4966,
        "longitude": 4.5421,
    }
    provider = FakeLLMProvider([json.dumps(with_coords), json.dumps(with_coords)])

    with pytest.raises(LLMSchemaValidationError) as exc:
        _run(provider)

    assert "latitude" in exc.value.problem
    assert "coordinates are never produced by the model" in exc.value.problem


def test_provider_unavailable_is_not_retried_by_the_base_class() -> None:
    provider = FakeLLMProvider([LLMProviderUnavailableError("down")])

    with pytest.raises(LLMProviderUnavailableError):
        _run(provider)

    assert len(provider.calls) == 1


def test_usage_merge_keeps_unknown_counts_unknown() -> None:
    merged = LLMUsage(prompt_tokens=10, completion_tokens=None).merged_with(
        LLMUsage(prompt_tokens=5, completion_tokens=7)
    )

    assert merged.prompt_tokens == 15
    assert merged.completion_tokens is None


def test_generate_text_returns_stripped_text() -> None:
    provider = FakeLLMProvider(["  hello there \n"])

    result = asyncio.run(provider.generate_text(MESSAGES))

    assert result.text == "hello there"
    assert result.provider == "fake"

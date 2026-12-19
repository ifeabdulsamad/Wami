"""Parsing and validation of raw model text."""

from __future__ import annotations

import pytest

from app.domain.location_extraction import AddressExtraction
from app.integrations.llm.base import LLMMessage
from app.integrations.llm.validation import SchemaProblem, build_repair_messages, parse_structured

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


def _json(payload: object) -> str:
    import json

    return json.dumps(payload, ensure_ascii=False)


def test_valid_object_parses() -> None:
    extraction = parse_structured(_json(VALID), AddressExtraction)

    assert extraction.structured_address.neighbourhood == "Tanke"
    assert extraction.language == "pcm"


def test_markdown_fence_is_stripped() -> None:
    extraction = parse_structured("```json\n" + _json(VALID) + "\n```", AddressExtraction)

    assert extraction.structured_address.city == "Ilorin"


def test_plain_fence_is_stripped() -> None:
    extraction = parse_structured("```\n" + _json(VALID) + "\n```", AddressExtraction)

    assert extraction.original_text.startswith("my house")


def test_empty_response_is_a_problem() -> None:
    with pytest.raises(SchemaProblem) as exc:
        parse_structured("   ", AddressExtraction)

    assert "empty" in str(exc.value)


def test_non_json_is_a_problem() -> None:
    with pytest.raises(SchemaProblem) as exc:
        parse_structured("Sure! Here is the extraction you asked for.", AddressExtraction)

    assert "valid JSON" in str(exc.value)


def test_json_array_is_not_an_object() -> None:
    with pytest.raises(SchemaProblem) as exc:
        parse_structured("[1, 2, 3]", AddressExtraction)

    assert "not an object" in str(exc.value)


def test_schema_violation_names_the_field_and_not_the_value() -> None:
    broken = dict(VALID)
    broken["confidence"] = 5
    broken["language"] = "igbo"

    with pytest.raises(SchemaProblem) as exc:
        parse_structured(_json(broken), AddressExtraction)

    message = str(exc.value)
    assert "confidence" in message
    assert "language" in message
    assert "igbo" not in message
    assert "5" not in message


def test_repair_messages_include_the_bad_answer_and_the_problem() -> None:
    original = [LLMMessage(role="system", content="rules")]
    repaired = build_repair_messages(original, "not json", "the response was not valid JSON")

    assert [m.role for m in repaired] == ["system", "assistant", "user"]
    assert repaired[1].content == "not json"
    assert "not valid JSON" in repaired[2].content
    assert "JSON object only" in repaired[2].content


def test_repair_messages_truncate_a_huge_bad_answer() -> None:
    repaired = build_repair_messages([], "x" * 10000, "problem")

    assert len(repaired[0].content) == 4000

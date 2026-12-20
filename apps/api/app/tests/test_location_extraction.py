"""The extraction schema: what it accepts, what it refuses, what it cannot contain."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.domain.location_extraction import (
    AddressExtraction,
    Landmark,
    StructuredAddress,
    TurnProposal,
    find_coordinate_key,
)


def base_payload() -> dict[str, object]:
    return {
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


def test_a_normal_extraction_validates() -> None:
    extraction = AddressExtraction.model_validate(base_payload())

    assert extraction.language == "pcm"
    assert extraction.structured_address.landmarks[0].name == "filling station"
    assert extraction.structured_address.is_searchable() is True


def test_there_is_no_coordinate_field_anywhere() -> None:
    fields = set(AddressExtraction.model_fields) | set(StructuredAddress.model_fields)
    assert not fields & {"latitude", "longitude", "lat", "lng", "coords", "coordinates"}


@pytest.mark.parametrize(
    "key", ["latitude", "longitude", "lat", "lng", "coordinates", "gps", "GeoPoint"]
)
def test_coordinate_keys_are_refused_at_any_depth(key: str) -> None:
    payload = base_payload()
    payload["structured_address"] = {**payload["structured_address"], key: 8.4966}  # type: ignore[dict-item]

    with pytest.raises(ValidationError) as exc:
        AddressExtraction.model_validate(payload)

    assert key.lower() in str(exc.value).lower()
    assert "not allowed" in str(exc.value)


def test_coordinate_keys_inside_a_landmark_are_refused() -> None:
    payload = base_payload()
    payload["structured_address"] = {
        **payload["structured_address"],  # type: ignore[dict-item]
        "landmarks": [{"name": "filling station", "lat": 8.4, "lng": 4.5}],
    }

    with pytest.raises(ValidationError) as exc:
        AddressExtraction.model_validate(payload)

    assert "not allowed" in str(exc.value)


def test_find_coordinate_key_reports_the_path() -> None:
    assert find_coordinate_key({"a": [{"latitude": 1}]}) == "a[0].latitude"
    assert find_coordinate_key({"a": {"b": 1}}) is None


def test_other_extra_fields_are_ignored_not_fatal() -> None:
    payload = base_payload()
    payload["reasoning"] = "the customer said Tanke"
    payload["structured_address"] = {**payload["structured_address"], "notes": "x"}  # type: ignore[dict-item]

    extraction = AddressExtraction.model_validate(payload)

    assert extraction.structured_address.neighbourhood == "Tanke"


def test_a_landmark_written_as_a_bare_string_is_accepted() -> None:
    payload = base_payload()
    payload["structured_address"] = {
        **payload["structured_address"],  # type: ignore[dict-item]
        "landmarks": ["old market"],
    }

    extraction = AddressExtraction.model_validate(payload)

    assert extraction.structured_address.landmarks == [Landmark(name="old market")]


def test_confidence_outside_zero_and_one_is_refused() -> None:
    with pytest.raises(ValidationError):
        AddressExtraction.model_validate({**base_payload(), "confidence": 1.2})


def test_unsupported_language_is_refused() -> None:
    with pytest.raises(ValidationError):
        AddressExtraction.model_validate({**base_payload(), "language": "igbo"})


def test_clarification_flag_without_a_reason_gets_a_generic_one() -> None:
    extraction = AddressExtraction.model_validate(
        {**base_payload(), "missing_information": [], "requires_clarification": True}
    )

    assert extraction.missing_information == ["more detail about the exact destination"]


def test_missing_information_overrules_a_false_flag() -> None:
    extraction = AddressExtraction.model_validate(
        {**base_payload(), "requires_clarification": False}
    )

    assert extraction.requires_clarification is True


def test_a_description_with_no_place_is_not_searchable() -> None:
    payload = base_payload()
    payload["structured_address"] = {
        "state": None,
        "city": None,
        "neighbourhood": None,
        "street": None,
        "landmarks": [],
        "directions": ["behind the yellow gate"],
    }

    extraction = AddressExtraction.model_validate(payload)

    assert extraction.structured_address.is_searchable() is False


def test_whitespace_is_collapsed_and_empty_strings_become_none() -> None:
    payload = base_payload()
    payload["structured_address"] = {
        **payload["structured_address"],  # type: ignore[dict-item]
        "neighbourhood": "  Tanke   Area ",
        "street": "   ",
    }

    extraction = AddressExtraction.model_validate(payload)

    assert extraction.structured_address.neighbourhood == "Tanke Area"
    assert extraction.structured_address.street is None


def test_lists_are_deduplicated_and_capped() -> None:
    payload = base_payload()
    payload["missing_information"] = ["street", "street", "landmark", "gate", "colour", "side", "x"]

    extraction = AddressExtraction.model_validate(payload)

    assert extraction.missing_information == ["street", "landmark", "gate", "colour", "side"]


def test_original_text_is_locked_to_the_customer_message() -> None:
    extraction = AddressExtraction.model_validate(base_payload())

    locked = extraction.locked_to_message("My house dey behind the filling station for Tanke!!")

    assert locked.original_text == "My house dey behind the filling station for Tanke!!"
    assert extraction.original_text != locked.original_text


def test_turn_proposal_rejects_an_unknown_next_action() -> None:
    payload = {
        **base_payload(),
        "intent": "provide_location",
        "next_action": "mark_as_verified",
        "customer_response": "All done!",
    }

    with pytest.raises(ValidationError) as exc:
        TurnProposal.model_validate(payload)

    assert "next_action" in str(exc.value)


def test_turn_proposal_accepts_the_closed_vocabulary() -> None:
    for action in (
        "extract_address",
        "ask_clarification",
        "search_location",
        "request_gps",
        "present_candidate",
        "await_confirmation",
        "complete_verification",
        "escalate",
        "end_conversation",
    ):
        payload = {
            **base_payload(),
            "intent": "provide_location",
            "next_action": action,
            "customer_response": "ok",
        }
        assert TurnProposal.model_validate(payload).next_action == action


def test_turn_proposal_round_trips_as_the_subclass() -> None:
    proposal = TurnProposal.model_validate(
        {
            **base_payload(),
            "intent": "provide_location",
            "next_action": "ask_clarification",
            "customer_response": "Which filling station?",
        }
    )

    locked = proposal.locked_to_message("raw message")

    assert isinstance(locked, TurnProposal)
    assert locked.original_text == "raw message"
    assert locked.next_action.value == "ask_clarification"

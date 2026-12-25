"""Pure conversation bookkeeping: counts, ordering, status mapping."""

from __future__ import annotations

from typing import Any
from uuid import uuid4

from app.domain import orchestrator
from app.domain.conversation import (
    TERMINAL_STATES,
    asked_questions,
    clarifications_asked,
    conversation_complete,
    conversation_status_for,
    find_turn_by_idempotency_key,
)


def _event(
    next_action: str | None,
    key: str | None = None,
    *,
    event_type: str = "turn",
    output: dict[str, Any] | None = None,
) -> dict[str, object]:
    return {
        "id": str(uuid4()),
        "event_type": event_type,
        "input_summary": {"idempotency_key": key},
        "output_data": output
        if output is not None
        else ({"next_action": next_action} if next_action else {}),
    }


def test_terminal_states_match_the_orchestrator() -> None:
    assert TERMINAL_STATES == orchestrator.TERMINAL_STATES


def test_status_follows_the_fine_grained_state() -> None:
    assert conversation_status_for("INITIALIZED") == "active"
    assert conversation_status_for("NEEDS_CLARIFICATION") == "active"
    assert conversation_status_for("SEARCHING_LOCATION") == "active"
    # A human still has to finish an escalated conversation.
    assert conversation_status_for("ESCALATED") == "active"
    assert conversation_status_for("VERIFIED") == "completed"
    assert conversation_status_for("COMPLETED") == "completed"
    assert conversation_status_for("FAILED") == "failed"


def test_only_terminal_states_end_the_conversation() -> None:
    assert conversation_complete("VERIFIED") is True
    assert conversation_complete("COMPLETED") is True
    assert conversation_complete("FAILED") is True
    assert conversation_complete("ESCALATED") is False
    assert conversation_complete("AWAITING_CONFIRMATION") is False


def test_only_clarification_turns_count() -> None:
    events: list[dict[str, Any]] = [
        _event("ask_clarification"),
        _event("search_location"),
        _event("ask_clarification"),
        _event(None),
        {"id": "x", "output_data": "not a dict"},
    ]

    assert clarifications_asked(events) == 2


def test_no_events_means_no_questions_yet() -> None:
    assert clarifications_asked([]) == 0


def test_asked_questions_are_the_assistant_lines_in_order() -> None:
    messages = [
        {"sender": "customer", "content": "my house dey Tanke"},
        {"sender": "assistant", "content": "Which filling station?"},
        {"sender": "customer", "content": "Total"},
        {"sender": "assistant", "content": "   "},
        {"sender": "system", "content": "session started"},
        {"sender": "assistant", "content": "Which side of the road?"},
    ]

    assert asked_questions(messages) == ("Which filling station?", "Which side of the road?")


REPLAYABLE = {
    "customer_message_id": "aaaaaaaa-0000-4000-8000-000000000001",
    "assistant_message_id": "aaaaaaaa-0000-4000-8000-000000000002",
    "next_action": "ask_clarification",
}


def test_an_idempotency_key_is_found_only_when_it_was_recorded() -> None:
    events = [
        _event(
            None,
            key="turn-1",
            output={**REPLAYABLE, "conversation_state": "NEEDS_CLARIFICATION"},
        ),
        _event("search_location"),
    ]

    assert find_turn_by_idempotency_key(events, "turn-1") is events[0]
    assert find_turn_by_idempotency_key(events, "turn-2") is None
    assert find_turn_by_idempotency_key(events, None) is None


def test_another_kind_of_ai_event_does_not_count_as_a_clarification() -> None:
    events = [
        _event("ask_clarification"),
        _event("ask_clarification", event_type="voice_turn"),
        _event("ask_clarification", event_type="summary"),
    ]

    assert clarifications_asked(events) == 1


def test_a_key_on_another_kind_of_event_is_not_replayed() -> None:
    events = [_event(None, key="turn-1", event_type="voice_turn", output=REPLAYABLE)]

    assert find_turn_by_idempotency_key(events, "turn-1") is None


def test_a_turn_without_its_message_ids_is_not_replayed() -> None:
    events: list[dict[str, Any]] = [
        _event(None, key="turn-1", output={"next_action": "ask_clarification"}),
        _event(None, key="turn-2", output={"next_action": "ask_clarification"}),
        {
            "id": "x",
            "event_type": "turn",
            "input_summary": {"idempotency_key": "turn-3"},
            "output_data": "junk",
        },
    ]

    assert find_turn_by_idempotency_key(events, "turn-1") is None
    assert find_turn_by_idempotency_key(events, "turn-3") is None

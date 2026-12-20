"""Pure conversation bookkeeping: counts, ordering, status mapping."""

from __future__ import annotations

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


def _event(next_action: str | None, key: str | None = None) -> dict[str, object]:
    return {
        "id": str(uuid4()),
        "event_type": "turn",
        "input_summary": {"idempotency_key": key},
        "output_data": {"next_action": next_action} if next_action else {},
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
    events = [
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


def test_an_idempotency_key_is_found_only_when_it_was_recorded() -> None:
    events = [_event("ask_clarification", key="turn-1"), _event("search_location")]

    assert find_turn_by_idempotency_key(events, "turn-1") is events[0]
    assert find_turn_by_idempotency_key(events, "turn-2") is None
    assert find_turn_by_idempotency_key(events, None) is None

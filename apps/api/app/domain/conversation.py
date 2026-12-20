"""Conversation bookkeeping that does not need a database or a model.

The orchestrator (``app.domain.orchestrator``) decides what a turn means. This module holds
the small, pure rules the conversation route needs around it: how many clarification
questions have already been asked, which questions those were, and what a conversation's
``status`` should be once its ``current_state`` moves.

Everything here is a pure function of rows the route already loaded, so the counts can be
tested without PostgREST or DeepSeek.
"""

from __future__ import annotations

from typing import Any

# Conversation states after which no further customer message is accepted by the
# orchestrator. Mirrors ``orchestrator.TERMINAL_STATES`` on purpose: the two are checked by
# a test so they cannot drift apart silently.
TERMINAL_STATES: frozenset[str] = frozenset({"VERIFIED", "COMPLETED", "FAILED"})

# ``conversation_status`` is the coarse lifecycle column; ``current_state`` is the fine one.
# A conversation is only ``completed`` once the destination is verified or the flow ended;
# ``ESCALATED`` stays active because a human still has to finish it.
_COMPLETED_STATES: frozenset[str] = frozenset({"VERIFIED", "COMPLETED"})


def conversation_status_for(state: str) -> str:
    """The ``conversations.status`` value that matches ``current_state``."""
    if state == "FAILED":
        return "failed"
    if state in _COMPLETED_STATES:
        return "completed"
    return "active"


def conversation_complete(state: str) -> bool:
    """True when the customer cannot continue the conversation."""
    return state in TERMINAL_STATES


def _turn_output(row: dict[str, Any]) -> dict[str, Any] | None:
    """The ``output_data`` of a conversation turn, or None for any other kind of event.

    ``ai_events`` is shared by every AI feature (voice, summaries, this route). Only rows
    with ``event_type == "turn"`` are this conversation's turns; counting or replaying
    another kind would corrupt the clarification budget.
    """
    if row.get("event_type") != "turn":
        return None
    output = row.get("output_data")
    return output if isinstance(output, dict) else None


def clarifications_asked(ai_events: list[dict[str, Any]]) -> int:
    """How many clarification questions the assistant has already asked.

    Counted from the ``ai_events`` rows, not from the message text, because the recorded
    ``next_action`` is the orchestrator's own decision and cannot be phrased away by the
    model. An event without a recorded action does not count.
    """
    total = 0
    for row in ai_events:
        output = _turn_output(row)
        if output is not None and output.get("next_action") == "ask_clarification":
            total += 1
    return total


def asked_questions(messages: list[dict[str, Any]]) -> tuple[str, ...]:
    """The assistant's previous replies, oldest first, for repeat detection."""
    return tuple(
        str(row.get("content") or "").strip()
        for row in messages
        if row.get("sender") == "assistant" and str(row.get("content") or "").strip()
    )


# A replay must be able to answer with the original ids and the original reply. The reply
# text lives in ``messages`` (by id), never in ``ai_events``, so a recorded turn is only
# replayable when the ids it points at are present.
_REPLAY_FIELDS = ("customer_message_id", "assistant_message_id", "next_action")


def find_turn_by_idempotency_key(
    ai_events: list[dict[str, Any]], key: str | None
) -> dict[str, Any] | None:
    """The recorded turn for ``Idempotency-Key``, if this request was already processed.

    Returns None for a key that matches an event which cannot be replayed (a different
    kind of event, or a turn whose message rows are gone). The caller then treats the
    request as new instead of failing.
    """
    if not key:
        return None
    for row in ai_events:
        summary = row.get("input_summary") or {}
        if not isinstance(summary, dict) or summary.get("idempotency_key") != key:
            continue
        output = _turn_output(row)
        if output is None or any(not output.get(field) for field in _REPLAY_FIELDS):
            continue
        return row
    return None

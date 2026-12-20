"""The closed vocabulary of actions the orchestrator may return.

Specified in ``AI AGENT ARCHITECTURE AND TOOL SPECIFICATIONS.md`` section 7.2. A model
answer that names anything else fails validation: unknown actions are rejected, not mapped
to the nearest known one.

The vocabulary is split in two on purpose. ``MODEL_PROPOSABLE_ACTIONS`` are decisions a
language model is qualified to make about the conversation. ``BACKEND_ONLY_ACTIONS``
describe operations the backend owns because they involve coordinates, candidates or the
confirmed state: a model may name them, and the orchestrator refuses and replaces them
with a deterministic action. That refusal is recorded in the turn plan so the caller can
audit it.
"""

from __future__ import annotations

from enum import StrEnum


class NextAction(StrEnum):
    EXTRACT_ADDRESS = "extract_address"
    ASK_CLARIFICATION = "ask_clarification"
    SEARCH_LOCATION = "search_location"
    REQUEST_GPS = "request_gps"
    PRESENT_CANDIDATE = "present_candidate"
    AWAIT_CONFIRMATION = "await_confirmation"
    COMPLETE_VERIFICATION = "complete_verification"
    ESCALATE = "escalate"
    END_CONVERSATION = "end_conversation"


MODEL_PROPOSABLE_ACTIONS: frozenset[NextAction] = frozenset(
    {
        NextAction.EXTRACT_ADDRESS,
        NextAction.ASK_CLARIFICATION,
        NextAction.SEARCH_LOCATION,
        NextAction.REQUEST_GPS,
        NextAction.ESCALATE,
        NextAction.END_CONVERSATION,
    }
)

# Everything here needs evidence the model does not have: a geocoder result, a candidate
# row, a customer decision. Only the backend may take these steps.
BACKEND_ONLY_ACTIONS: frozenset[NextAction] = frozenset(
    {
        NextAction.PRESENT_CANDIDATE,
        NextAction.AWAIT_CONFIRMATION,
        NextAction.COMPLETE_VERIFICATION,
    }
)

# The conversation state each action moves to. ``END_CONVERSATION`` has no target: the
# reply closes the exchange but the conversation row stays as it is, because COMPLETED is
# not a transition the AI actor is allowed to make (``AI_ALLOWED_CONVERSATION_TARGETS``).
ACTION_STATE_TARGETS: dict[NextAction, str | None] = {
    NextAction.ASK_CLARIFICATION: "NEEDS_CLARIFICATION",
    NextAction.SEARCH_LOCATION: "SEARCHING_LOCATION",
    NextAction.REQUEST_GPS: "AWAITING_GPS",
    NextAction.ESCALATE: "ESCALATED",
    NextAction.END_CONVERSATION: None,
}

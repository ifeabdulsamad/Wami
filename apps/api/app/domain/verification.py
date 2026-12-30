"""Verification state machines.

Three related but separate fields, deliberately not collapsed (technical-architecture.md
section 6.6, reconciliation section 3):

* ``verification_status`` on the address: what is known about this destination.
* ``session_status`` on the verification session: what stage the clarification is at.
* ``conversation_state`` on the conversation: where the AI dialogue is.

Only an explicit customer decision can move anything to confirmed or VERIFIED. The model,
the geocoder and a completed phone call cannot. That rule is enforced here rather than in
the prompt, so it holds even when the model is wrong or hostile.

Transition tables are defined in Docs/STATE_MACHINES.md. Change them there first.
"""

from __future__ import annotations

from datetime import UTC, datetime
from enum import StrEnum
from typing import Any

from app.domain.errors import ActorNotPermitted, ConfirmationRequired
from app.domain.transitions import require_transition

# ---------------------------------------------------------------------------
# Enumerations
# ---------------------------------------------------------------------------


class VerificationStatus(StrEnum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    CANDIDATE_FOUND = "candidate_found"
    AWAITING_CONFIRMATION = "awaiting_confirmation"
    CONFIRMED = "confirmed"
    NEEDS_REVIEW = "needs_review"
    FAILED = "failed"


class SessionStatus(StrEnum):
    PENDING = "pending"
    COLLECTING_INFORMATION = "collecting_information"
    AWAITING_GPS = "awaiting_gps"
    AWAITING_CONFIRMATION = "awaiting_confirmation"
    CONFIRMED = "confirmed"
    REJECTED = "rejected"
    EXPIRED = "expired"
    ESCALATED = "escalated"
    FAILED = "failed"


class ConversationState(StrEnum):
    INITIALIZED = "INITIALIZED"
    GREETING = "GREETING"
    LANGUAGE_SELECTION = "LANGUAGE_SELECTION"
    COLLECTING_ADDRESS = "COLLECTING_ADDRESS"
    EXTRACTING = "EXTRACTING"
    NEEDS_CLARIFICATION = "NEEDS_CLARIFICATION"
    SEARCHING_LOCATION = "SEARCHING_LOCATION"
    AWAITING_GPS = "AWAITING_GPS"
    AWAITING_CONFIRMATION = "AWAITING_CONFIRMATION"
    VERIFIED = "VERIFIED"
    ESCALATED = "ESCALATED"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


class DeliveryStatus(StrEnum):
    AWAITING_ADDRESS = "awaiting_address"
    ADDRESS_CONFIRMED = "address_confirmed"
    ASSIGNED = "assigned"
    PICKED_UP = "picked_up"
    IN_TRANSIT = "in_transit"
    ARRIVED = "arrived"
    DELIVERED = "delivered"
    DELIVERY_FAILED = "delivery_failed"
    CANCELLED = "cancelled"


class Actor(StrEnum):
    """Who or what is asking for the transition. Recorded for the audit trail."""

    VENDOR = "vendor"
    RIDER = "rider"
    ADMIN = "admin"
    CUSTOMER = "customer"
    SYSTEM = "system"
    AI = "ai"


# ---------------------------------------------------------------------------
# Transition tables
#
# Enum members do not hash like their string values, so tables are keyed and valued by
# plain strings. Callers pass strings, never enum members.
# ---------------------------------------------------------------------------


def _table(rows: dict[str, frozenset[str]]) -> dict[str, frozenset[str]]:
    """Normalise a table to plain strings.

    Enum members are str subclasses, so str(member) is the member value. Doing this
    once here means every lookup and comparison downstream is a plain string compare
    and cannot silently miss because enum hashing differs from str hashing.
    """
    return {str(key): frozenset(str(value) for value in values) for key, values in rows.items()}


VERIFICATION_TRANSITIONS: dict[str, frozenset[str]] = _table(
    {
        VerificationStatus.PENDING: frozenset(
            {
                VerificationStatus.IN_PROGRESS,
                VerificationStatus.NEEDS_REVIEW,
                VerificationStatus.FAILED,
            }
        ),
        VerificationStatus.IN_PROGRESS: frozenset(
            {
                VerificationStatus.CANDIDATE_FOUND,
                VerificationStatus.NEEDS_REVIEW,
                VerificationStatus.FAILED,
            }
        ),
        VerificationStatus.CANDIDATE_FOUND: frozenset(
            {
                VerificationStatus.AWAITING_CONFIRMATION,
                VerificationStatus.IN_PROGRESS,
                VerificationStatus.NEEDS_REVIEW,
                VerificationStatus.FAILED,
            }
        ),
        VerificationStatus.AWAITING_CONFIRMATION: frozenset(
            {
                VerificationStatus.CONFIRMED,
                VerificationStatus.IN_PROGRESS,
                VerificationStatus.NEEDS_REVIEW,
                VerificationStatus.FAILED,
            }
        ),
        VerificationStatus.NEEDS_REVIEW: frozenset(
            {
                VerificationStatus.IN_PROGRESS,
                VerificationStatus.FAILED,
            }
        ),
        VerificationStatus.CONFIRMED: frozenset(),
        VerificationStatus.FAILED: frozenset({VerificationStatus.IN_PROGRESS}),
    }
)

SESSION_TRANSITIONS: dict[str, frozenset[str]] = _table(
    {
        SessionStatus.PENDING: frozenset(
            {
                SessionStatus.COLLECTING_INFORMATION,
                SessionStatus.EXPIRED,
                SessionStatus.FAILED,
            }
        ),
        SessionStatus.COLLECTING_INFORMATION: frozenset(
            {
                SessionStatus.AWAITING_GPS,
                SessionStatus.AWAITING_CONFIRMATION,
                SessionStatus.ESCALATED,
                SessionStatus.EXPIRED,
                SessionStatus.FAILED,
            }
        ),
        SessionStatus.AWAITING_GPS: frozenset(
            {
                SessionStatus.COLLECTING_INFORMATION,
                SessionStatus.AWAITING_CONFIRMATION,
                SessionStatus.ESCALATED,
                SessionStatus.EXPIRED,
                SessionStatus.FAILED,
            }
        ),
        SessionStatus.AWAITING_CONFIRMATION: frozenset(
            {
                SessionStatus.CONFIRMED,
                SessionStatus.REJECTED,
                SessionStatus.COLLECTING_INFORMATION,
                SessionStatus.ESCALATED,
                SessionStatus.EXPIRED,
                SessionStatus.FAILED,
            }
        ),
        SessionStatus.REJECTED: frozenset(
            {
                SessionStatus.COLLECTING_INFORMATION,
                SessionStatus.ESCALATED,
                SessionStatus.EXPIRED,
            }
        ),
        SessionStatus.ESCALATED: frozenset(
            {
                SessionStatus.COLLECTING_INFORMATION,
                SessionStatus.FAILED,
            }
        ),
        SessionStatus.CONFIRMED: frozenset(),
        SessionStatus.EXPIRED: frozenset(),
        SessionStatus.FAILED: frozenset(),
    }
)

CONVERSATION_TRANSITIONS: dict[str, frozenset[str]] = _table(
    {
        ConversationState.INITIALIZED: frozenset(
            {ConversationState.GREETING, ConversationState.FAILED}
        ),
        ConversationState.GREETING: frozenset(
            {
                ConversationState.LANGUAGE_SELECTION,
                ConversationState.COLLECTING_ADDRESS,
                ConversationState.FAILED,
            }
        ),
        ConversationState.LANGUAGE_SELECTION: frozenset(
            {ConversationState.COLLECTING_ADDRESS, ConversationState.FAILED}
        ),
        ConversationState.COLLECTING_ADDRESS: frozenset(
            {ConversationState.EXTRACTING, ConversationState.FAILED}
        ),
        ConversationState.EXTRACTING: frozenset(
            {
                ConversationState.NEEDS_CLARIFICATION,
                ConversationState.SEARCHING_LOCATION,
                ConversationState.FAILED,
            }
        ),
        ConversationState.NEEDS_CLARIFICATION: frozenset(
            {
                ConversationState.COLLECTING_ADDRESS,
                ConversationState.ESCALATED,
                ConversationState.FAILED,
            }
        ),
        ConversationState.SEARCHING_LOCATION: frozenset(
            {
                ConversationState.AWAITING_CONFIRMATION,
                ConversationState.AWAITING_GPS,
                ConversationState.NEEDS_CLARIFICATION,
                ConversationState.FAILED,
            }
        ),
        ConversationState.AWAITING_GPS: frozenset(
            {
                ConversationState.AWAITING_CONFIRMATION,
                ConversationState.NEEDS_CLARIFICATION,
                ConversationState.FAILED,
            }
        ),
        ConversationState.AWAITING_CONFIRMATION: frozenset(
            {
                ConversationState.VERIFIED,
                ConversationState.NEEDS_CLARIFICATION,
                ConversationState.ESCALATED,
                ConversationState.FAILED,
            }
        ),
        ConversationState.VERIFIED: frozenset({ConversationState.COMPLETED}),
        ConversationState.ESCALATED: frozenset(
            {ConversationState.COMPLETED, ConversationState.FAILED}
        ),
        ConversationState.COMPLETED: frozenset(),
        ConversationState.FAILED: frozenset(),
    }
)

DELIVERY_TRANSITIONS: dict[str, frozenset[str]] = _table(
    {
        DeliveryStatus.AWAITING_ADDRESS: frozenset(
            {DeliveryStatus.ADDRESS_CONFIRMED, DeliveryStatus.CANCELLED}
        ),
        DeliveryStatus.ADDRESS_CONFIRMED: frozenset(
            {DeliveryStatus.ASSIGNED, DeliveryStatus.AWAITING_ADDRESS, DeliveryStatus.CANCELLED}
        ),
        DeliveryStatus.ASSIGNED: frozenset(
            {DeliveryStatus.PICKED_UP, DeliveryStatus.AWAITING_ADDRESS, DeliveryStatus.CANCELLED}
        ),
        DeliveryStatus.PICKED_UP: frozenset(
            {DeliveryStatus.IN_TRANSIT, DeliveryStatus.DELIVERY_FAILED}
        ),
        DeliveryStatus.IN_TRANSIT: frozenset(
            {DeliveryStatus.ARRIVED, DeliveryStatus.DELIVERY_FAILED}
        ),
        DeliveryStatus.ARRIVED: frozenset(
            {DeliveryStatus.DELIVERED, DeliveryStatus.DELIVERY_FAILED}
        ),
        DeliveryStatus.DELIVERED: frozenset(),
        DeliveryStatus.DELIVERY_FAILED: frozenset(),
        DeliveryStatus.CANCELLED: frozenset(),
    }
)

# Model output may cause these and nothing else. It can never confirm anything.
AI_ALLOWED_VERIFICATION_TARGETS: frozenset[str] = frozenset(
    {
        str(VerificationStatus.CANDIDATE_FOUND),
        str(VerificationStatus.NEEDS_REVIEW),
        str(VerificationStatus.FAILED),
    }
)

AI_ALLOWED_SESSION_TARGETS: frozenset[str] = frozenset(
    {
        str(SessionStatus.AWAITING_GPS),
        str(SessionStatus.ESCALATED),
        str(SessionStatus.FAILED),
    }
)

AI_ALLOWED_CONVERSATION_TARGETS: frozenset[str] = frozenset(
    {
        str(ConversationState.NEEDS_CLARIFICATION),
        str(ConversationState.SEARCHING_LOCATION),
        str(ConversationState.AWAITING_GPS),
        str(ConversationState.ESCALATED),
        str(ConversationState.FAILED),
    }
)


# ---------------------------------------------------------------------------
# Confirmation guard
# ---------------------------------------------------------------------------


def require_explicit_customer_confirmation(actor: Actor, explicit_confirmation: bool) -> None:
    """Only an explicit customer decision may confirm a destination.

    ``explicit_confirmation`` must come from a recorded customer action such as the
    confirm endpoint, never from a model response or a geocoder result.
    """
    if actor is not Actor.CUSTOMER:
        raise ConfirmationRequired(
            f"confirmation requires actor 'customer', got '{actor}'. "
            "AI output, geocoder results and completed calls cannot confirm a destination."
        )
    if not explicit_confirmation:
        raise ConfirmationRequired(
            "confirmation requires an explicit customer decision (confirmation=true)"
        )


def _block_ai(actor: Actor, target: str, allowed: frozenset[str], field: str) -> None:
    if actor is Actor.AI and target not in allowed:
        raise ActorNotPermitted(actor=str(actor), target=target, field=field)


# ---------------------------------------------------------------------------
# Transitions
# ---------------------------------------------------------------------------


def transition_verification_status(
    current: VerificationStatus,
    target: VerificationStatus,
    *,
    actor: Actor,
    explicit_confirmation: bool = False,
) -> VerificationStatus:
    """Validate a verification_status change and return the new status."""
    if target is VerificationStatus.CONFIRMED:
        require_explicit_customer_confirmation(actor, explicit_confirmation)
    else:
        _block_ai(actor, str(target), AI_ALLOWED_VERIFICATION_TARGETS, "verification_status")

    require_transition(
        VERIFICATION_TRANSITIONS,
        field="verification_status",
        current=str(current),
        target=str(target),
    )
    return target


def transition_session_status(
    current: SessionStatus,
    target: SessionStatus,
    *,
    actor: Actor,
    explicit_confirmation: bool = False,
) -> SessionStatus:
    """Validate a verification session status change and return the new status."""
    if target is SessionStatus.CONFIRMED:
        require_explicit_customer_confirmation(actor, explicit_confirmation)
    else:
        _block_ai(actor, str(target), AI_ALLOWED_SESSION_TARGETS, "session_status")

    require_transition(
        SESSION_TRANSITIONS,
        field="session_status",
        current=str(current),
        target=str(target),
    )
    return target


def transition_conversation_state(
    current: ConversationState,
    target: ConversationState,
    *,
    actor: Actor,
    explicit_confirmation: bool = False,
) -> ConversationState:
    """Validate a conversation state change and return the new state."""
    if target is ConversationState.VERIFIED:
        require_explicit_customer_confirmation(actor, explicit_confirmation)
    else:
        _block_ai(actor, str(target), AI_ALLOWED_CONVERSATION_TARGETS, "conversation_state")

    require_transition(
        CONVERSATION_TRANSITIONS,
        field="conversation_state",
        current=str(current),
        target=str(target),
    )
    return target


def transition_delivery_status(
    current: DeliveryStatus,
    target: DeliveryStatus,
    *,
    verified_address: bool,
) -> DeliveryStatus:
    """Validate a delivery status change.

    Moving from awaiting_address to address_confirmed requires the address to be
    confirmed already. Assigning a rider to an unconfirmed address is a vendor override
    and must go through the audited path described in ADR-008 D-5, not through here.
    """
    if (
        current is DeliveryStatus.AWAITING_ADDRESS
        and target is DeliveryStatus.ADDRESS_CONFIRMED
        and not verified_address
    ):
        raise ConfirmationRequired(
            "delivery cannot move to address_confirmed until the address is "
            "confirmed by the customer"
        )

    require_transition(
        DELIVERY_TRANSITIONS,
        field="delivery_status",
        current=str(current),
        target=str(target),
    )
    return target


def are_coords_expired(
    address: dict[str, Any], *, now: datetime | None = None
) -> bool:
    """True when cached provider coordinates passed coords_expires_at (ADR-008 D-4).

    Customer GPS pins never expire. Stale provider coordinates must never be presented
    as a confirmed destination.
    """
    if not address or address.get("source") == "customer_gps":
        return False
    raw = address.get("coords_expires_at")
    if not raw:
        return False
    try:
        expires_at = datetime.fromisoformat(str(raw).replace("Z", "+00:00"))
    except ValueError:
        return False
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=UTC)
    current = now or datetime.now(UTC)
    return expires_at <= current

"""Rider rules: who may be assigned, what a rider may change, and what ends the job.

The transition table for ``delivery_status`` stays in ``app.domain.verification``. This
module answers only the questions that are specific to riders:

* may this rider take work at all (active, available);
* may this delivery take a rider in its current status, and is a written override reason
  required (ADR-008 D-5);
* which statuses a rider may report, and which of them close the assignment;
* whether a report-issue note says enough to be useful.

Everything here is a pure function over rows the endpoint already fetched, so the rules
are tested without HTTP or a database.
"""

from __future__ import annotations

from typing import Any

from app.domain.errors import DomainError

# A rider never sets these: the vendor assigns and cancels, the customer confirms.
RIDER_REPORTABLE_STATUSES: frozenset[str] = frozenset(
    {"picked_up", "in_transit", "arrived", "delivered", "delivery_failed"}
)
TERMINAL_DELIVERY_STATUSES: frozenset[str] = frozenset({"delivered", "delivery_failed"})
# ``busy`` is written by the assignment path, never chosen by the rider.
RIDER_SELF_AVAILABILITY: frozenset[str] = frozenset({"available", "offline"})
MIN_OVERRIDE_REASON_LENGTH = 10
MIN_ISSUE_NOTE_LENGTH = 10


class RiderNotAssignable(DomainError):
    """The rider cannot take a delivery right now."""


class RiderAssignmentRefused(DomainError):
    """The delivery is not in a status a vendor may assign a rider in."""


class OverrideReasonRequired(DomainError):
    """Assigning before the customer confirmed needs a written reason (ADR-008 D-5)."""


class RiderAvailabilityLocked(DomainError):
    """The rider still holds a delivery, so availability stays as it is."""


class RiderRequestRefused(DomainError):
    """A report the rider sent that the rules will not accept."""


def require_rider_assignable(rider: dict[str, Any]) -> None:
    """An inactive, busy or offline rider cannot be given a delivery."""
    if not rider.get("is_active", False):
        raise RiderNotAssignable("Rider is not active")
    availability = str(rider.get("availability_status") or "offline")
    if availability != "available":
        raise RiderNotAssignable(f"Rider is {availability}, not available")


def assignment_override(
    delivery_status: str,
    address_confirmed: bool,
    override_reason: str | None,
) -> bool:
    """Check the delivery may take a rider now; True means it is a vendor override.

    ``address_confirmed`` is the ordinary path and ``assigned`` is a reassignment; neither
    needs a reason. ``awaiting_address`` is an override: ADR-008 D-5 requires a reason of
    at least ten characters, which the caller writes to the audit log. Every other status
    already has a rider or has ended, so it is refused.
    """
    if delivery_status in {"address_confirmed", "assigned"}:
        return False
    if delivery_status == "awaiting_address":
        if address_confirmed:
            return False
        reason = (override_reason or "").strip()
        if len(reason) < MIN_OVERRIDE_REASON_LENGTH:
            raise OverrideReasonRequired(
                "The customer has not confirmed this destination. Assigning a rider anyway "
                f"needs an override_reason of at least {MIN_OVERRIDE_REASON_LENGTH} characters"
            )
        return True
    raise RiderAssignmentRefused(
        f"Delivery is {delivery_status}. A rider can only be assigned while the delivery is "
        "awaiting_address with a reason, address_confirmed, or assigned for a swap"
    )


def require_reportable_status(target: str) -> None:
    """A rider may report the five execution statuses and nothing else."""
    if target not in RIDER_REPORTABLE_STATUSES:
        raise RiderRequestRefused(
            f"A rider cannot set delivery status '{target}'. Allowed: "
            + ", ".join(sorted(RIDER_REPORTABLE_STATUSES))
        )


def closes_assignment(delivery_status: str) -> bool:
    """True when this delivery status ends the job, so the assignment is closed."""
    return delivery_status in TERMINAL_DELIVERY_STATUSES


def require_availability_change(
    target: str, *, has_active_delivery: bool
) -> None:
    """A rider may switch between available and offline, but not abandon a live job."""
    if target not in RIDER_SELF_AVAILABILITY:
        raise RiderRequestRefused(
            "Availability is set to available or offline by the rider; busy is set by an "
            "assignment"
        )
    if has_active_delivery and target == "offline":
        raise RiderAvailabilityLocked(
            "You still have a delivery assigned. Deliver it or report an issue first"
        )


def require_issue_note(note: str) -> str:
    """A report-issue note has to say something. Returns the collapsed note."""
    cleaned = " ".join(note.split())
    if len(cleaned) < MIN_ISSUE_NOTE_LENGTH:
        raise RiderRequestRefused(
            f"A report needs at least {MIN_ISSUE_NOTE_LENGTH} characters so the vendor can act"
        )
    return cleaned

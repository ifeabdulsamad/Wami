"""Rider rules without HTTP or a database."""

from __future__ import annotations

import pytest

from app.domain.rider import (
    OverrideReasonRequired,
    RiderAssignmentRefused,
    RiderAvailabilityLocked,
    RiderNotAssignable,
    RiderRequestRefused,
    assignment_override,
    closes_assignment,
    require_availability_change,
    require_issue_note,
    require_reportable_status,
    require_rider_assignable,
)

AVAILABLE = {"id": "r1", "is_active": True, "availability_status": "available"}


def test_an_active_available_rider_can_be_assigned() -> None:
    require_rider_assignable(AVAILABLE)


@pytest.mark.parametrize("availability", ["busy", "offline"])
def test_a_busy_or_offline_rider_cannot(availability: str) -> None:
    with pytest.raises(RiderNotAssignable) as exc:
        require_rider_assignable({**AVAILABLE, "availability_status": availability})
    assert availability in str(exc.value)


def test_an_inactive_rider_cannot_be_assigned_even_when_available() -> None:
    with pytest.raises(RiderNotAssignable, match="not active"):
        require_rider_assignable({**AVAILABLE, "is_active": False})


def test_a_confirmed_delivery_needs_no_override_reason() -> None:
    assert assignment_override("address_confirmed", True, None) is False


def test_a_reassignment_needs_no_override_reason() -> None:
    assert assignment_override("assigned", True, None) is False


def test_assigning_before_confirmation_needs_a_reason_of_ten_characters() -> None:
    with pytest.raises(OverrideReasonRequired) as exc:
        assignment_override("awaiting_address", False, "urgent")
    assert "override_reason" in str(exc.value)


def test_a_blank_reason_does_not_count() -> None:
    with pytest.raises(OverrideReasonRequired):
        assignment_override("awaiting_address", False, "              ")


def test_a_written_reason_marks_the_assignment_as_an_override() -> None:
    reason = "customer on the phone, going now"
    assert assignment_override("awaiting_address", False, reason) is True


def test_an_already_confirmed_address_is_not_an_override_even_if_the_row_lags() -> None:
    assert assignment_override("awaiting_address", True, None) is False


@pytest.mark.parametrize("status", ["picked_up", "delivered", "cancelled", "in_transit"])
def test_a_delivery_already_moving_cannot_take_another_rider(status: str) -> None:
    with pytest.raises(RiderAssignmentRefused) as exc:
        assignment_override(status, True, "customer on the phone, going now")
    assert status in str(exc.value)


def test_a_rider_reports_only_the_five_execution_statuses() -> None:
    for status in ("picked_up", "in_transit", "arrived", "delivered", "delivery_failed"):
        require_reportable_status(status)
    for status in ("assigned", "cancelled", "address_confirmed", "awaiting_address"):
        with pytest.raises(RiderRequestRefused):
            require_reportable_status(status)


def test_only_delivered_and_failed_close_the_assignment() -> None:
    assert closes_assignment("delivered") is True
    assert closes_assignment("delivery_failed") is True
    assert closes_assignment("arrived") is False
    assert closes_assignment("picked_up") is False


def test_a_rider_with_a_delivery_cannot_go_offline() -> None:
    with pytest.raises(RiderAvailabilityLocked):
        require_availability_change("offline", has_active_delivery=True)
    require_availability_change("available", has_active_delivery=True)
    require_availability_change("offline", has_active_delivery=False)


def test_busy_is_never_self_service() -> None:
    with pytest.raises(RiderRequestRefused, match="busy"):
        require_availability_change("busy", has_active_delivery=False)


def test_a_report_note_must_say_something() -> None:
    with pytest.raises(RiderRequestRefused):
        require_issue_note("no gate")


def test_a_report_note_is_whitespace_collapsed() -> None:
    assert require_issue_note("  the gate   was locked\nby security ") == (
        "the gate was locked by security"
    )

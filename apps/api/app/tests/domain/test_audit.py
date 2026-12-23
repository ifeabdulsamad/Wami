"""Tests for audit record construction and its refusal to carry sensitive values."""

from __future__ import annotations

import pytest

from app.domain.audit import (
    FORBIDDEN_METADATA_KEYS,
    InMemoryAuditWriter,
    build_audit_event,
    record_all,
    sanitise_metadata,
    transition_audit_event,
)


class TestSensitiveMetadata:
    @pytest.mark.parametrize("key", sorted(FORBIDDEN_METADATA_KEYS))
    def test_forbidden_key_is_rejected(self, key: str) -> None:
        with pytest.raises(ValueError) as exc:
            sanitise_metadata({key: "anything"})
        assert key in str(exc.value)

    def test_phone_number_cannot_be_written_to_the_audit_trail(self) -> None:
        with pytest.raises(ValueError):
            transition_audit_event(
                field="verification_status",
                previous="pending",
                new="in_progress",
                actor_role="vendor",
                extra={"phone_number": "08030000000"},
            )

    def test_long_strings_are_truncated(self) -> None:
        clean = sanitise_metadata({"note": "x" * 500})
        assert len(clean["note"]) == 203
        assert clean["note"].endswith("...")

    def test_safe_metadata_passes_through(self) -> None:
        clean = sanitise_metadata({"field": "session_status", "to": "confirmed"})
        assert clean == {"field": "session_status", "to": "confirmed"}


class TestEvents:
    def test_transition_event_records_before_and_after(self) -> None:
        event = transition_audit_event(
            field="verification_status",
            previous="awaiting_confirmation",
            new="confirmed",
            actor_role="customer",
            actor_id="customer-1",
        )
        assert event.action == "verification_status.changed"
        assert event.metadata == {
            "field": "verification_status",
            "from": "awaiting_confirmation",
            "to": "confirmed",
        }
        assert event.actor_role == "customer"

    def test_build_event_defaults_to_no_metadata(self) -> None:
        event = build_audit_event(
            action="delivery.assigned",
            entity_type="delivery",
            entity_id="delivery-1",
            actor_role="vendor",
        )
        assert event.metadata == {}
        assert event.actor_id is None

    def test_writer_keeps_order(self) -> None:
        writer = InMemoryAuditWriter()
        record_all(
            writer,
            [
                transition_audit_event(
                    field="session_status",
                    previous="pending",
                    new="collecting_information",
                    actor_role="system",
                ),
                transition_audit_event(
                    field="verification_status",
                    previous="pending",
                    new="in_progress",
                    actor_role="system",
                ),
            ],
        )
        assert [event.action for event in writer.events] == [
            "session_status.changed",
            "verification_status.changed",
        ]

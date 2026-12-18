"""Audit trail records for state changes.

The audit_logs table is append only (see 0001_initial_schema.sql). This module builds the
records and refuses to carry sensitive values, so a careless caller cannot write a full
phone number, a raw token or a customer message into the log (AGENTS.md section 7).
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import Any, Protocol

# Keys that must never reach an audit record. Adding a name here is a deliberate
# security decision; see AGENTS.md section 7.
FORBIDDEN_METADATA_KEYS: frozenset[str] = frozenset(
    {
        "phone_number",
        "phone",
        "raw_token",
        "token",
        "token_hash",
        "authorization",
        "api_key",
        "service_role_key",
        "jwt_secret",
        "latitude",
        "longitude",
        "transcript",
        "message",
        "content",
        "original_description",
    }
)

MAX_METADATA_STRING = 200


@dataclass(frozen=True)
class AuditEvent:
    """One append-only audit record."""

    action: str
    entity_type: str
    entity_id: str
    actor_role: str
    actor_id: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


class AuditWriter(Protocol):
    """Anything that can persist an audit event. The database writer satisfies this."""

    def record(self, event: AuditEvent) -> None:  # pragma: no cover - protocol
        ...


class InMemoryAuditWriter:
    """Test double. Never use in a production path."""

    def __init__(self) -> None:
        self.events: list[AuditEvent] = []

    def record(self, event: AuditEvent) -> None:
        self.events.append(event)


def build_audit_event(
    *,
    action: str,
    entity_type: str,
    entity_id: str,
    actor_role: str,
    actor_id: str | None = None,
    metadata: dict[str, Any] | None = None,
) -> AuditEvent:
    """Create an audit event, refusing sensitive metadata keys."""
    clean = sanitise_metadata(metadata or {})
    return AuditEvent(
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        actor_role=actor_role,
        actor_id=actor_id,
        metadata=clean,
    )


def sanitise_metadata(metadata: dict[str, Any]) -> dict[str, Any]:
    """Reject forbidden keys and truncate long strings."""
    forbidden = sorted(set(metadata) & FORBIDDEN_METADATA_KEYS)
    if forbidden:
        raise ValueError(
            "audit metadata must not contain sensitive keys: " + ", ".join(forbidden)
        )

    clean: dict[str, Any] = {}
    for key, value in metadata.items():
        if isinstance(value, str) and len(value) > MAX_METADATA_STRING:
            clean[key] = value[:MAX_METADATA_STRING] + "..."
        else:
            clean[key] = value
    return clean


def transition_audit_event(
    *,
    field: str,
    previous: str,
    new: str,
    actor_role: str,
    actor_id: str | None = None,
    extra: dict[str, Any] | None = None,
) -> AuditEvent:
    """Build the standard audit record for a state transition."""
    metadata: dict[str, Any] = {"field": field, "from": previous, "to": new}
    if extra:
        metadata.update(extra)
    return build_audit_event(
        action=f"{field}.changed",
        entity_type=field,
        entity_id=actor_id or "system",
        actor_role=actor_role,
        actor_id=actor_id,
        metadata=metadata,
    )


def record_all(writer: AuditWriter, events: Iterable[AuditEvent]) -> None:
    """Write several events in order."""
    for event in events:
        writer.record(event)

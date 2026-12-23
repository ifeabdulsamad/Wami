"""Domain errors raised by the verification and lifecycle rules.

These are plain domain errors. The API layer maps them to HTTP responses, so they
carry the state information the handler needs instead of a message only.
"""

from __future__ import annotations


class DomainError(ValueError):
    """Base class for deterministic business rule violations."""


class InvalidTransition(DomainError):
    """A state transition that the state machine does not allow."""

    def __init__(self, field: str, current: str, target: str, allowed: tuple[str, ...]) -> None:
        self.field = field
        self.current = current
        self.target = target
        self.allowed = allowed
        allowed_text = ", ".join(allowed) if allowed else "none (terminal state)"
        super().__init__(
            f"{field} cannot move from '{current}' to '{target}'. "
            f"Allowed from '{current}': {allowed_text}"
        )


class ConfirmationRequired(DomainError):
    """A destination cannot be confirmed without an explicit customer decision."""

    def __init__(self, detail: str) -> None:
        super().__init__(detail)


class ActorNotPermitted(DomainError):
    """The actor is not allowed to cause this transition."""

    def __init__(self, actor: str, target: str, field: str) -> None:
        self.actor = actor
        self.target = target
        self.field = field
        super().__init__(f"actor '{actor}' may not move {field} to '{target}'")

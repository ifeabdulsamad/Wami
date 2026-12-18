"""Generic transition table checks.

A state machine is a mapping from a state to the states it may move to. Anything not
listed is rejected. Terminal states map to an empty set.
"""

from __future__ import annotations

from collections.abc import Mapping

from app.domain.errors import InvalidTransition


def allowed_targets(table: Mapping[str, frozenset[str]], current: str) -> frozenset[str]:
    """Return the states reachable from ``current``. Unknown states have no targets."""
    return table.get(current, frozenset())


def is_terminal(table: Mapping[str, frozenset[str]], current: str) -> bool:
    """True when no transition out of ``current`` is defined."""
    return len(allowed_targets(table, current)) == 0


def can_transition(table: Mapping[str, frozenset[str]], current: str, target: str) -> bool:
    """True only when ``current`` to ``target`` is a documented transition."""
    return target in allowed_targets(table, current)


def require_transition(
    table: Mapping[str, frozenset[str]],
    *,
    field: str,
    current: str,
    target: str,
) -> None:
    """Raise :class:`InvalidTransition` unless the move is documented."""
    allowed = allowed_targets(table, current)
    if target not in allowed:
        raise InvalidTransition(
            field=field,
            current=current,
            target=target,
            allowed=tuple(sorted(allowed)),
        )

"""Customer verification token generation and checking.

Contract: Docs/SPECIFICATION_RECONCILIATION.md section 6 and ADR-005.

The raw token is shown to the customer once, inside the verification link. Only the hash
and a short prefix are stored, so a database leak does not hand over working links.
"""

from __future__ import annotations

import hashlib
import hmac
import secrets
from dataclasses import dataclass
from datetime import datetime

TOKEN_BYTES = 32
PREFIX_LENGTH = 8


@dataclass(frozen=True)
class IssuedToken:
    """One token issue. ``raw_token`` is for the link and must not be persisted."""

    raw_token: str
    token_hash: str
    token_prefix: str


def hash_token(raw_token: str, pepper: str) -> str:
    """Return the stored form of a token: sha256(pepper:raw_token)."""
    if not pepper:
        raise ValueError("VERIFICATION_TOKEN_PEPPER must not be empty")
    if not raw_token:
        raise ValueError("raw token must not be empty")
    digest = hashlib.sha256(f"{pepper}:{raw_token}".encode()).hexdigest()
    return digest


def generate_verification_token(pepper: str) -> IssuedToken:
    """Create a new 256-bit token, its stored hash, and its lookup prefix."""
    raw_token = secrets.token_urlsafe(TOKEN_BYTES)
    return IssuedToken(
        raw_token=raw_token,
        token_hash=hash_token(raw_token, pepper),
        token_prefix=raw_token[:PREFIX_LENGTH],
    )


def verify_token(raw_token: str, token_hash: str, pepper: str) -> bool:
    """Constant time check that a presented token matches a stored hash."""
    if not raw_token or not token_hash:
        return False
    return hmac.compare_digest(hash_token(raw_token, pepper), token_hash)


def is_token_usable(*, expires_at: datetime, revoked_at: datetime | None, now: datetime) -> bool:
    """A token is usable only while unrevoked and unexpired."""
    if revoked_at is not None:
        return False
    return now < expires_at

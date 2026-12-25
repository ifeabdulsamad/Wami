"""Tests for customer verification tokens."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from app.domain.tokens import (
    generate_verification_token,
    hash_token,
    is_token_usable,
    verify_token,
)

PEPPER = "unit-test-pepper"


class TestGeneration:
    def test_token_has_enough_entropy_and_a_prefixed_lookup(self) -> None:
        issued = generate_verification_token(PEPPER)

        assert len(issued.raw_token) >= 32
        assert issued.token_prefix == issued.raw_token[:8]
        assert issued.token_hash == hash_token(issued.raw_token, PEPPER)
        assert issued.raw_token not in issued.token_hash

    def test_two_issues_never_collide(self) -> None:
        tokens = {generate_verification_token(PEPPER).raw_token for _ in range(50)}
        assert len(tokens) == 50

    def test_empty_pepper_is_refused(self) -> None:
        with pytest.raises(ValueError):
            generate_verification_token("")

    def test_empty_token_is_refused(self) -> None:
        with pytest.raises(ValueError):
            hash_token("", PEPPER)


class TestVerification:
    def test_correct_token_matches(self) -> None:
        issued = generate_verification_token(PEPPER)
        assert verify_token(issued.raw_token, issued.token_hash, PEPPER) is True

    def test_wrong_pepper_fails(self) -> None:
        issued = generate_verification_token(PEPPER)
        assert verify_token(issued.raw_token, issued.token_hash, "other-pepper") is False

    def test_tampered_token_fails(self) -> None:
        issued = generate_verification_token(PEPPER)
        assert verify_token(issued.raw_token + "x", issued.token_hash, PEPPER) is False

    def test_empty_inputs_are_false_not_errors(self) -> None:
        assert verify_token("", "somehash", PEPPER) is False
        assert verify_token("sometoken", "", PEPPER) is False


class TestUsability:
    NOW = datetime(2026, 12, 18, 12, 0, tzinfo=UTC)

    def test_fresh_token_is_usable(self) -> None:
        assert is_token_usable(
            expires_at=self.NOW + timedelta(hours=24), revoked_at=None, now=self.NOW
        )

    def test_expired_token_is_not_usable(self) -> None:
        assert not is_token_usable(
            expires_at=self.NOW - timedelta(seconds=1), revoked_at=None, now=self.NOW
        )

    def test_expiry_boundary_is_not_usable(self) -> None:
        assert not is_token_usable(expires_at=self.NOW, revoked_at=None, now=self.NOW)

    def test_revoked_token_is_not_usable_even_before_expiry(self) -> None:
        assert not is_token_usable(
            expires_at=self.NOW + timedelta(hours=24),
            revoked_at=self.NOW - timedelta(minutes=1),
            now=self.NOW,
        )

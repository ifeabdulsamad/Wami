"""Valid and invalid transitions for the verification state machine."""

from __future__ import annotations

import pytest

from app.domain.errors import ActorNotPermitted, ConfirmationRequired, InvalidTransition
from app.domain.transitions import allowed_targets, is_terminal
from app.domain.verification import (
    CONVERSATION_TRANSITIONS,
    DELIVERY_TRANSITIONS,
    SESSION_TRANSITIONS,
    VERIFICATION_TRANSITIONS,
    Actor,
    ConversationState,
    DeliveryStatus,
    SessionStatus,
    VerificationStatus,
    transition_conversation_state,
    transition_delivery_status,
    transition_session_status,
    transition_verification_status,
)


class TestHappyPath:
    def test_full_verification_path(self) -> None:
        status = VerificationStatus.PENDING
        for target in (
            VerificationStatus.IN_PROGRESS,
            VerificationStatus.CANDIDATE_FOUND,
            VerificationStatus.AWAITING_CONFIRMATION,
        ):
            status = transition_verification_status(status, target, actor=Actor.SYSTEM)

        assert status is VerificationStatus.AWAITING_CONFIRMATION

        status = transition_verification_status(
            status,
            VerificationStatus.CONFIRMED,
            actor=Actor.CUSTOMER,
            explicit_confirmation=True,
        )
        assert status is VerificationStatus.CONFIRMED

    def test_confirmed_is_terminal(self) -> None:
        assert is_terminal(VERIFICATION_TRANSITIONS, str(VerificationStatus.CONFIRMED))
        with pytest.raises(InvalidTransition) as exc:
            transition_verification_status(
                VerificationStatus.CONFIRMED,
                VerificationStatus.IN_PROGRESS,
                actor=Actor.ADMIN,
            )
        assert "terminal state" in str(exc.value)

    def test_vendor_can_send_for_review(self) -> None:
        result = transition_verification_status(
            VerificationStatus.CANDIDATE_FOUND,
            VerificationStatus.NEEDS_REVIEW,
            actor=Actor.VENDOR,
        )
        assert result is VerificationStatus.NEEDS_REVIEW


class TestInvalidTransitions:
    def test_cannot_skip_straight_to_confirmed(self) -> None:
        with pytest.raises(InvalidTransition):
            transition_verification_status(
                VerificationStatus.PENDING,
                VerificationStatus.CONFIRMED,
                actor=Actor.CUSTOMER,
                explicit_confirmation=True,
            )

    def test_unknown_state_is_rejected(self) -> None:
        with pytest.raises(InvalidTransition):
            transition_verification_status(
                VerificationStatus.PENDING,
                "verified",  # type: ignore[arg-type]
                actor=Actor.SYSTEM,
            )

    def test_failed_can_retry_but_not_jump_forward(self) -> None:
        with pytest.raises(InvalidTransition):
            transition_verification_status(
                VerificationStatus.FAILED,
                VerificationStatus.CANDIDATE_FOUND,
                actor=Actor.SYSTEM,
            )
        assert transition_verification_status(
            VerificationStatus.FAILED, VerificationStatus.IN_PROGRESS, actor=Actor.SYSTEM
        ) is VerificationStatus.IN_PROGRESS


class TestConfirmationRule:
    def test_ai_cannot_confirm_a_destination(self) -> None:
        with pytest.raises(ConfirmationRequired):
            transition_verification_status(
                VerificationStatus.AWAITING_CONFIRMATION,
                VerificationStatus.CONFIRMED,
                actor=Actor.AI,
                explicit_confirmation=True,
            )

    def test_geocoder_or_system_cannot_confirm(self) -> None:
        with pytest.raises(ConfirmationRequired):
            transition_verification_status(
                VerificationStatus.AWAITING_CONFIRMATION,
                VerificationStatus.CONFIRMED,
                actor=Actor.SYSTEM,
                explicit_confirmation=True,
            )

    def test_customer_without_explicit_flag_cannot_confirm(self) -> None:
        with pytest.raises(ConfirmationRequired):
            transition_verification_status(
                VerificationStatus.AWAITING_CONFIRMATION,
                VerificationStatus.CONFIRMED,
                actor=Actor.CUSTOMER,
                explicit_confirmation=False,
            )

    def test_ai_may_only_propose_candidates_never_confirm(self) -> None:
        with pytest.raises(ActorNotPermitted):
            transition_verification_status(
                VerificationStatus.IN_PROGRESS,
                VerificationStatus.AWAITING_CONFIRMATION,
                actor=Actor.AI,
            )

    def test_ai_may_report_candidates_and_review(self) -> None:
        assert transition_verification_status(
            VerificationStatus.IN_PROGRESS,
            VerificationStatus.CANDIDATE_FOUND,
            actor=Actor.AI,
        ) is VerificationStatus.CANDIDATE_FOUND
        assert transition_verification_status(
            VerificationStatus.IN_PROGRESS,
            VerificationStatus.NEEDS_REVIEW,
            actor=Actor.AI,
        ) is VerificationStatus.NEEDS_REVIEW


class TestSessionMachine:
    def test_customer_confirmation_is_required_for_session_confirmed(self) -> None:
        with pytest.raises(ConfirmationRequired):
            transition_session_status(
                SessionStatus.AWAITING_CONFIRMATION,
                SessionStatus.CONFIRMED,
                actor=Actor.AI,
                explicit_confirmation=True,
            )

    def test_rejection_returns_to_collecting_information(self) -> None:
        assert transition_session_status(
            SessionStatus.REJECTED,
            SessionStatus.COLLECTING_INFORMATION,
            actor=Actor.CUSTOMER,
        ) is SessionStatus.COLLECTING_INFORMATION

    def test_expired_session_is_terminal(self) -> None:
        with pytest.raises(InvalidTransition):
            transition_session_status(
                SessionStatus.EXPIRED,
                SessionStatus.COLLECTING_INFORMATION,
                actor=Actor.SYSTEM,
            )

    def test_session_cannot_auto_expire_a_confirmed_session(self) -> None:
        with pytest.raises(InvalidTransition):
            transition_session_status(
                SessionStatus.CONFIRMED, SessionStatus.EXPIRED, actor=Actor.SYSTEM
            )


class TestConversationMachine:
    def test_greeting_cannot_jump_to_verified(self) -> None:
        with pytest.raises(InvalidTransition):
            transition_conversation_state(
                ConversationState.GREETING,
                ConversationState.VERIFIED,
                actor=Actor.CUSTOMER,
                explicit_confirmation=True,
            )

    def test_verified_requires_the_customer(self) -> None:
        with pytest.raises(ConfirmationRequired):
            transition_conversation_state(
                ConversationState.AWAITING_CONFIRMATION,
                ConversationState.VERIFIED,
                actor=Actor.AI,
                explicit_confirmation=True,
            )

    def test_verified_then_completed(self) -> None:
        state = transition_conversation_state(
            ConversationState.AWAITING_CONFIRMATION,
            ConversationState.VERIFIED,
            actor=Actor.CUSTOMER,
            explicit_confirmation=True,
        )
        assert (
            transition_conversation_state(
                state, ConversationState.COMPLETED, actor=Actor.SYSTEM
            )
            is ConversationState.COMPLETED
        )


class TestDeliveryMachine:
    def test_cannot_confirm_address_delivery_state_without_a_confirmed_address(self) -> None:
        with pytest.raises(ConfirmationRequired):
            transition_delivery_status(
                DeliveryStatus.AWAITING_ADDRESS,
                DeliveryStatus.ADDRESS_CONFIRMED,
                verified_address=False,
            )

    def test_confirmed_address_allows_the_move(self) -> None:
        assert transition_delivery_status(
            DeliveryStatus.AWAITING_ADDRESS,
            DeliveryStatus.ADDRESS_CONFIRMED,
            verified_address=True,
        ) is DeliveryStatus.ADDRESS_CONFIRMED

    def test_cannot_skip_verification_straight_to_assigned(self) -> None:
        with pytest.raises(InvalidTransition):
            transition_delivery_status(
                DeliveryStatus.AWAITING_ADDRESS,
                DeliveryStatus.ASSIGNED,
                verified_address=False,
            )

    def test_delivered_is_terminal(self) -> None:
        with pytest.raises(InvalidTransition):
            transition_delivery_status(
                DeliveryStatus.DELIVERED,
                DeliveryStatus.IN_TRANSIT,
                verified_address=True,
            )

    def test_delivery_failed_is_reachable_from_the_road(self) -> None:
        for current in (
            DeliveryStatus.PICKED_UP,
            DeliveryStatus.IN_TRANSIT,
            DeliveryStatus.ARRIVED,
        ):
            assert transition_delivery_status(
                current, DeliveryStatus.DELIVERY_FAILED, verified_address=True
            ) is DeliveryStatus.DELIVERY_FAILED


class TestTablesAreSane:
    def test_every_state_in_each_table_is_a_known_enum_value(self) -> None:
        for table, enum in (
            (VERIFICATION_TRANSITIONS, VerificationStatus),
            (SESSION_TRANSITIONS, SessionStatus),
            (CONVERSATION_TRANSITIONS, ConversationState),
            (DELIVERY_TRANSITIONS, DeliveryStatus),
        ):
            known = {str(member) for member in enum}
            assert set(table) <= known
            for targets in table.values():
                assert targets <= known

    def test_every_enum_value_has_a_row(self) -> None:
        assert set(VERIFICATION_TRANSITIONS) == {str(m) for m in VerificationStatus}
        assert set(SESSION_TRANSITIONS) == {str(m) for m in SessionStatus}
        assert set(CONVERSATION_TRANSITIONS) == {str(m) for m in ConversationState}
        assert set(DELIVERY_TRANSITIONS) == {str(m) for m in DeliveryStatus}

    def test_only_expected_terminals_are_terminal(self) -> None:
        assert is_terminal(SESSION_TRANSITIONS, str(SessionStatus.CONFIRMED))
        assert is_terminal(SESSION_TRANSITIONS, str(SessionStatus.EXPIRED))
        assert is_terminal(CONVERSATION_TRANSITIONS, str(ConversationState.COMPLETED))
        assert not is_terminal(SESSION_TRANSITIONS, str(SessionStatus.REJECTED))

    def test_allowed_targets_is_empty_for_unknown_states(self) -> None:
        assert allowed_targets(VERIFICATION_TRANSITIONS, "nonsense") == frozenset()

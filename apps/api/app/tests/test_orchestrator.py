"""Orchestrator rules: bounded clarification, refused backend actions, safe replies."""

from __future__ import annotations

import asyncio
import dataclasses
import json

from app.domain.location_extraction import TurnProposal
from app.domain.next_actions import BACKEND_ONLY_ACTIONS, NextAction
from app.domain.orchestrator import (
    MAX_CLARIFICATION_QUESTIONS,
    TEMPLATES,
    TurnContext,
    TurnPlan,
    plan_turn,
    route_conversation_state,
    run_turn,
)
from app.integrations.llm.base import LLMProviderUnavailableError
from app.integrations.llm.providers.fake import FakeLLMProvider

MESSAGE = "my house dey behind the filling station for Tanke"


def proposal(**overrides: object) -> TurnProposal:
    payload: dict[str, object] = {
        "language": "pcm",
        "original_text": MESSAGE,
        "structured_address": {
            "state": None,
            "city": "Ilorin",
            "neighbourhood": "Tanke",
            "street": None,
            "landmarks": [
                {"name": "filling station", "type": "fuel_station", "relationship": "behind"}
            ],
            "directions": ["behind the filling station"],
        },
        "missing_information": ["which filling station"],
        "requires_clarification": True,
        "confidence": 0.82,
        "intent": "provide_location",
        "next_action": "ask_clarification",
        "customer_response": "Which filling station is your house behind?",
        "conversation_complete": False,
    }
    payload.update(overrides)
    return TurnProposal.model_validate(payload)


def context(**overrides: object) -> TurnContext:
    values: dict[str, object] = {
        "conversation_state": "EXTRACTING",
        "original_description": MESSAGE,
        "language": "pcm",
        "clarifications_asked": 0,
        "asked_questions": (),
    }
    values.update(overrides)
    return TurnContext(**values)  # type: ignore[arg-type]


# ---------------------------------------------------------------------------
# State routing
# ---------------------------------------------------------------------------


class TestRouteConversationState:
    def test_same_state_needs_no_steps(self) -> None:
        assert route_conversation_state("EXTRACTING", "NEEDS_CLARIFICATION") == (
            "NEEDS_CLARIFICATION",
        )
        assert route_conversation_state("NEEDS_CLARIFICATION", "NEEDS_CLARIFICATION") == ()

    def test_clarification_loop_goes_through_collecting_then_extracting(self) -> None:
        assert route_conversation_state("NEEDS_CLARIFICATION", "SEARCHING_LOCATION") == (
            "COLLECTING_ADDRESS",
            "EXTRACTING",
            "SEARCHING_LOCATION",
        )

    def test_gps_is_reached_through_searching(self) -> None:
        assert route_conversation_state("EXTRACTING", "AWAITING_GPS") == (
            "SEARCHING_LOCATION",
            "AWAITING_GPS",
        )

    def test_terminal_states_cannot_go_anywhere(self) -> None:
        assert route_conversation_state("COMPLETED", "NEEDS_CLARIFICATION") is None
        assert route_conversation_state("VERIFIED", "SEARCHING_LOCATION") is None

    def test_escalated_cannot_go_back_to_clarifying(self) -> None:
        assert route_conversation_state("ESCALATED", "NEEDS_CLARIFICATION") is None

    def test_unknown_state_has_no_path(self) -> None:
        assert route_conversation_state("SOMEWHERE_ELSE", "NEEDS_CLARIFICATION") is None


# ---------------------------------------------------------------------------
# Decisions
# ---------------------------------------------------------------------------


class TestClarification:
    def test_accepted_proposal_moves_to_needs_clarification(self) -> None:
        plan = plan_turn(context(), proposal())

        assert plan.next_action is NextAction.ASK_CLARIFICATION
        assert plan.conversation_state == "NEEDS_CLARIFICATION"
        assert plan.state_path == ("NEEDS_CLARIFICATION",)
        assert plan.clarifications_asked == 1
        assert plan.customer_response == "Which filling station is your house behind?"
        assert plan.model_used is True
        assert plan.fallback_used is False
        assert plan.reason == "model_proposal_accepted"

    def test_question_budget_is_bounded(self) -> None:
        plan = plan_turn(
            context(clarifications_asked=MAX_CLARIFICATION_QUESTIONS), proposal()
        )

        assert plan.next_action is NextAction.ESCALATE
        assert plan.conversation_state == "ESCALATED"
        assert "clarification_budget_exhausted" in plan.reason
        assert plan.clarifications_asked == MAX_CLARIFICATION_QUESTIONS

    def test_the_third_question_is_still_allowed(self) -> None:
        plan = plan_turn(context(clarifications_asked=MAX_CLARIFICATION_QUESTIONS - 1), proposal())

        assert plan.next_action is NextAction.ASK_CLARIFICATION
        assert plan.clarifications_asked == MAX_CLARIFICATION_QUESTIONS

    def test_a_repeated_question_is_replaced_with_a_template(self) -> None:
        plan = plan_turn(
            context(asked_questions=("Which filling station is your house behind?",)),
            proposal(),
        )

        assert plan.next_action is NextAction.ASK_CLARIFICATION
        assert plan.customer_response != "Which filling station is your house behind?"
        assert plan.customer_response == (
            "Could you tell me a bit more about the which filling station?"
        )

    def test_a_repeat_with_no_missing_items_falls_back_to_the_default(self) -> None:
        plan = plan_turn(
            context(asked_questions=("Which filling station is your house behind?",)),
            proposal(missing_information=[], requires_clarification=False),
        )

        assert plan.customer_response == TEMPLATES["clarification_default"]


class TestBackendOnlyActions:
    @staticmethod
    def _ready(**overrides: object) -> TurnProposal:
        """A proposal with enough evidence to search, so a refusal derives search."""
        values: dict[str, object] = {
            "next_action": "complete_verification",
            "missing_information": [],
            "requires_clarification": False,
            "customer_response": "Confirmed!",
        }
        values.update(overrides)
        return proposal(**values)

    def test_complete_verification_from_the_model_is_refused(self) -> None:
        plan = plan_turn(
            context(), self._ready(customer_response="Confirmed!")
        )

        assert plan.next_action is NextAction.SEARCH_LOCATION
        assert plan.reason == "backend_only_action_refused:complete_verification"
        assert plan.customer_response != "Confirmed!"

    def test_await_confirmation_is_refused(self) -> None:
        plan = plan_turn(context(), self._ready(next_action="await_confirmation"))

        assert plan.next_action is NextAction.SEARCH_LOCATION
        assert plan.reason.startswith("backend_only_action_refused")

    def test_present_candidate_is_refused(self) -> None:
        plan = plan_turn(context(), self._ready(next_action="present_candidate"))

        assert plan.next_action is NextAction.SEARCH_LOCATION
        assert plan.reason == "backend_only_action_refused:present_candidate"

    def test_no_backend_only_action_ever_survives_planning(self) -> None:
        for action in BACKEND_ONLY_ACTIONS:
            plan = plan_turn(context(), self._ready(next_action=str(action)))
            assert plan.next_action not in BACKEND_ONLY_ACTIONS

    def test_a_refusal_while_information_is_still_missing_asks_a_question(self) -> None:
        plan = plan_turn(
            context(),
            self._ready(
                missing_information=["which filling station"], requires_clarification=True
            ),
        )

        assert plan.next_action is NextAction.ASK_CLARIFICATION
        assert plan.reason == "backend_only_action_refused:complete_verification"

    def test_refusal_with_nothing_searchable_asks_a_question_instead(self) -> None:
        vague = proposal(
            next_action="complete_verification",
            structured_address={
                "state": None,
                "city": None,
                "neighbourhood": None,
                "street": None,
                "landmarks": [],
                "directions": ["behind the yellow gate"],
            },
            missing_information=["nearest street"],
        )

        plan = plan_turn(context(), vague)

        assert plan.next_action is NextAction.ASK_CLARIFICATION


class TestSearchAndEscalation:
    def test_search_from_a_concrete_description_is_accepted(self) -> None:
        plan = plan_turn(
            context(conversation_state="NEEDS_CLARIFICATION"),
            proposal(
                next_action="search_location",
                missing_information=[],
                requires_clarification=False,
                customer_response="Thank you. I will look for that location now.",
            ),
        )

        assert plan.next_action is NextAction.SEARCH_LOCATION
        assert plan.conversation_state == "SEARCHING_LOCATION"
        assert plan.state_path == ("COLLECTING_ADDRESS", "EXTRACTING", "SEARCHING_LOCATION")

    def test_search_with_only_a_landmark_and_no_area_is_turned_into_a_question(self) -> None:
        landmark_only = proposal(
            next_action="search_location",
            structured_address={
                "state": None,
                "city": None,
                "neighbourhood": None,
                "street": None,
                "landmarks": [{"name": "yellow gate"}],
                "directions": [],
            },
            missing_information=["area"],
            requires_clarification=True,
        )

        plan = plan_turn(context(), landmark_only)

        assert plan.next_action is NextAction.ASK_CLARIFICATION
        assert plan.reason == "search_without_place_anchor"

    def test_search_while_the_model_still_wants_clarification_asks_instead(self) -> None:
        hesitant = proposal(next_action="search_location")

        plan = plan_turn(context(), hesitant)

        assert plan.next_action is NextAction.ASK_CLARIFICATION
        assert plan.reason == "search_deferred_for_clarification"

    def test_search_without_any_place_is_turned_into_a_question(self) -> None:
        vague = proposal(
            next_action="search_location",
            structured_address={
                "state": None,
                "city": None,
                "neighbourhood": None,
                "street": None,
                "landmarks": [],
                "directions": ["near the junction"],
            },
            missing_information=["area or landmark"],
        )

        plan = plan_turn(context(), vague)

        assert plan.next_action is NextAction.ASK_CLARIFICATION
        assert plan.reason == "search_without_searchable_evidence"

    def test_escalation_on_the_first_turn_is_deferred(self) -> None:
        plan = plan_turn(
            context(),
            proposal(
                next_action="escalate",
                missing_information=[],
                requires_clarification=False,
            ),
        )

        assert plan.next_action is NextAction.SEARCH_LOCATION
        assert plan.reason == "escalation_deferred_before_any_question"

    def test_escalation_on_the_first_turn_with_a_vague_message_asks_instead(self) -> None:
        plan = plan_turn(context(), proposal(next_action="escalate"))

        assert plan.next_action is NextAction.ASK_CLARIFICATION
        assert plan.reason == "escalation_deferred_before_any_question"

    def test_escalation_after_a_question_is_allowed(self) -> None:
        plan = plan_turn(context(clarifications_asked=1), proposal(next_action="escalate"))

        assert plan.next_action is NextAction.ESCALATE
        assert plan.conversation_state == "ESCALATED"

    def test_extract_address_resolves_to_an_actual_move(self) -> None:
        plan = plan_turn(context(), proposal(next_action="extract_address"))

        assert plan.next_action in {NextAction.SEARCH_LOCATION, NextAction.ASK_CLARIFICATION}
        assert plan.reason == "extract_action_resolved"

    def test_request_gps_routes_through_searching(self) -> None:
        plan = plan_turn(
            context(),
            proposal(
                next_action="request_gps",
                customer_response="Share your position if you are there.",
            ),
        )

        assert plan.next_action is NextAction.REQUEST_GPS
        assert plan.conversation_state == "AWAITING_GPS"
        assert plan.state_path == ("SEARCHING_LOCATION", "AWAITING_GPS")

    def test_end_conversation_does_not_move_the_state(self) -> None:
        plan = plan_turn(
            context(),
            proposal(next_action="end_conversation", customer_response="Thank you, goodbye."),
        )

        assert plan.next_action is NextAction.END_CONVERSATION
        assert plan.conversation_state == "EXTRACTING"
        assert plan.state_path == ()


class TestReplySafety:
    def test_a_reply_claiming_confirmation_is_replaced(self) -> None:
        plan = plan_turn(
            context(),
            proposal(
                next_action="search_location",
                missing_information=[],
                requires_clarification=False,
                customer_response="Your location is confirmed!",
            ),
        )

        assert "confirmed" not in plan.customer_response.lower()
        assert plan.customer_response == TEMPLATES["search"]

    def test_a_reply_mentioning_verification_is_replaced(self) -> None:
        plan = plan_turn(
            context(),
            proposal(
                next_action="search_location",
                missing_information=[],
                requires_clarification=False,
                customer_response="Verification is complete.",
            ),
        )

        assert plan.customer_response == TEMPLATES["search"]

    def test_a_reply_with_coordinates_is_replaced(self) -> None:
        plan = plan_turn(
            context(),
            proposal(
                next_action="search_location",
                missing_information=[],
                requires_clarification=False,
                customer_response="I found it at 8.4966, 4.5421.",
            ),
        )

        assert "8.4966" not in plan.customer_response


class TestFallbackAndTerminal:
    def test_no_proposal_degrades_to_a_template_question(self) -> None:
        plan = plan_turn(context(), None)

        assert plan.next_action is NextAction.ASK_CLARIFICATION
        assert plan.customer_response == TEMPLATES["clarification_default"]
        assert plan.model_used is False
        assert plan.fallback_used is True
        assert plan.reason == "model_unavailable"

    def test_no_proposal_with_the_budget_spent_escalates(self) -> None:
        plan = plan_turn(context(clarifications_asked=MAX_CLARIFICATION_QUESTIONS), None)

        assert plan.next_action is NextAction.ESCALATE
        assert plan.fallback_used is True

    def test_a_closed_conversation_is_left_closed(self) -> None:
        plan = plan_turn(context(conversation_state="COMPLETED"), proposal())

        assert plan.next_action is NextAction.END_CONVERSATION
        assert plan.conversation_state == "COMPLETED"
        assert plan.reason == "conversation_already_closed"
        assert plan.model_used is False

    def test_an_escalated_conversation_stays_escalated(self) -> None:
        plan = plan_turn(context(conversation_state="ESCALATED"), proposal())

        assert plan.next_action is NextAction.ESCALATE
        assert plan.conversation_state == "ESCALATED"
        assert plan.state_path == ()
        assert "target_unreachable_from_ESCALATED" in plan.reason


class TestRunTurn:
    def test_a_valid_answer_is_used_and_the_message_is_locked(self) -> None:
        provider = FakeLLMProvider([json.dumps({**proposal().model_dump(), "language": "pcm"})])

        plan = asyncio.run(run_turn(provider, context=context(), message="RAW customer words!!"))

        assert plan.model_used is True
        assert plan.provider == "fake"
        assert plan.model == "fake-model"
        assert plan.extraction is not None
        assert plan.extraction.original_text == "RAW customer words!!"
        assert plan.next_action is NextAction.ASK_CLARIFICATION

    def test_a_bad_first_answer_is_repaired(self) -> None:
        provider = FakeLLMProvider(
            ["not json at all", json.dumps(proposal().model_dump(mode="json"))]
        )

        plan = asyncio.run(run_turn(provider, context=context(), message=MESSAGE))

        assert plan.repair_attempts == 1
        assert plan.next_action is NextAction.ASK_CLARIFICATION

    def test_provider_failure_does_not_raise(self) -> None:
        provider = FakeLLMProvider([LLMProviderUnavailableError("down")])

        plan = asyncio.run(run_turn(provider, context=context(), message=MESSAGE))

        assert plan.model_used is False
        assert plan.fallback_used is True
        assert plan.next_action is NextAction.ASK_CLARIFICATION
        assert plan.reason.startswith("llm_error:llm_unavailable")
        assert plan.extraction is None

    def test_unusable_output_falls_back_after_one_repair(self) -> None:
        provider = FakeLLMProvider(["nope", "still nope"])

        plan = asyncio.run(run_turn(provider, context=context(), message=MESSAGE))

        assert plan.model_used is False
        assert plan.fallback_used is True
        assert plan.reason.startswith("llm_error:llm_schema_error")

    def test_the_plan_has_no_coordinate_field(self) -> None:
        names = {field.name for field in dataclasses.fields(TurnPlan)}
        assert not names & {"latitude", "longitude", "lat", "lng", "coordinates", "gps"}

    def test_the_next_action_is_always_a_closed_vocabulary_member(self) -> None:
        allowed = {action.value for action in NextAction}
        plans = [
            plan_turn(context(), proposal()),
            plan_turn(context(), None),
            plan_turn(context(clarifications_asked=3), proposal()),
            plan_turn(context(conversation_state="COMPLETED"), proposal()),
        ]

        assert all(str(plan.next_action) in allowed for plan in plans)

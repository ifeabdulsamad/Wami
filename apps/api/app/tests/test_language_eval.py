"""Tests for the language evaluation set and its scoring.

No network: the harness is handed proposals directly, and the end-to-end check uses the
scripted fake provider.
"""

from __future__ import annotations

import asyncio
from typing import Any

from app.domain.location_extraction import TurnProposal
from app.domain.orchestrator import TurnContext, plan_turn
from app.eval import load_dataset, score_case
from app.eval.harness import evaluate
from app.integrations.llm.base import LLMTimeoutError
from app.integrations.llm.providers.fake import FakeLLMProvider


def _proposal(**overrides: Any) -> TurnProposal:
    """A valid proposal, with the fields a test cares about overridden."""
    payload: dict[str, Any] = {
        "language": "pcm",
        "original_text": "my house dey behind the filling station for Tanke",
        "structured_address": {
            "city": "Ilorin",
            "neighbourhood": "Tanke",
            "landmarks": [{"name": "filling station", "relationship": "behind"}],
        },
        "missing_information": [],
        "requires_clarification": False,
        "confidence": 0.8,
        "intent": "provide_location",
        "next_action": "search_location",
        "customer_response": "I have Tanke here. Which filling station is it?",
        "conversation_complete": False,
    }
    payload.update(overrides)
    return TurnProposal.model_validate(payload)


def _plan(case_message: str, proposal: TurnProposal, language: str = "pcm") -> Any:
    context = TurnContext(
        conversation_state="COLLECTING_ADDRESS",
        original_description=case_message,
        language=language,
    )
    return plan_turn(context, proposal.locked_to_message(case_message))


# ---------------------------------------------------------------------------
# The dataset itself
# ---------------------------------------------------------------------------


def test_dataset_covers_every_supported_language() -> None:
    dataset = load_dataset()

    assert len(dataset.cases) == 32
    assert dataset.count_by_language() == {"en": 8, "yo": 8, "pcm": 8, "ha": 8}
    assert dataset.review_status == "draft"
    assert "native speaker" in dataset.review_note


def test_every_action_in_the_rubric_is_a_real_action() -> None:
    dataset = load_dataset()
    allowed = {action.value for case in dataset.cases for action in case.next_action_any}

    assert allowed <= {"ask_clarification", "search_location", "escalate", "end_conversation"}
    assert {"ask_clarification", "search_location", "escalate"} <= allowed


def test_expected_language_always_includes_the_case_language() -> None:
    dataset = load_dataset()

    for case in dataset.cases:
        assert case.language in case.expected_language_any, case.id


def test_diacritic_cases_actually_carry_marks() -> None:
    dataset = load_dataset()
    marked = [case for case in dataset.cases if case.diacritics]

    assert marked, "no case checks diacritics"
    for case in marked:
        assert case.message != case.message.encode("ascii", "ignore").decode(), case.id
        assert case.language == "yo", case.id


# ---------------------------------------------------------------------------
# Scoring
# ---------------------------------------------------------------------------


def test_a_good_answer_scores_clean() -> None:
    dataset = load_dataset()
    case = next(item for item in dataset.cases if item.id == "pcm-tanke-filling-station")
    proposal = _proposal()
    proposal = proposal.model_copy(update={"original_text": case.message})

    outcome = score_case(case, proposal, _plan(case.message, proposal))

    assert outcome.language_correct is True
    assert outcome.anchors_found is True
    assert outcome.decision_correct is True
    assert outcome.invented_places == ()
    assert outcome.clean is True


def test_a_missing_anchor_is_reported() -> None:
    dataset = load_dataset()
    case = next(item for item in dataset.cases if item.id == "pcm-tanke-filling-station")
    proposal = _proposal(
        original_text=case.message,
        structured_address={"city": "Ilorin", "landmarks": []},
    )

    outcome = score_case(case, proposal, _plan(case.message, proposal))

    assert outcome.anchors_found is False


def test_an_invented_landmark_is_caught() -> None:
    dataset = load_dataset()
    case = next(item for item in dataset.cases if item.id == "pcm-tanke-filling-station")
    proposal = _proposal(
        original_text=case.message,
        structured_address={
            "neighbourhood": "Tanke",
            "landmarks": [{"name": "Chicken Republic Tanke"}],
        },
    )

    outcome = score_case(case, proposal, _plan(case.message, proposal))

    assert "Chicken Republic Tanke" in outcome.invented_places
    assert outcome.clean is False


def test_a_translated_landmark_is_not_counted_as_invented() -> None:
    dataset = load_dataset()
    case = next(item for item in dataset.cases if item.id == "ha-oja-oba")
    proposal = _proposal(
        language="ha",
        original_text=case.message,
        structured_address={"city": "Ilorin", "landmarks": [{"name": "Oja Oba market"}]},
        requires_clarification=False,
    )

    # "kasuwar Oja Oba" -> "Oja Oba market": every word comes from the message or the
    # accepted terms, so nothing was invented.
    outcome = score_case(case, proposal, _plan(case.message, proposal, language="ha"))

    assert outcome.invented_places == ()
    assert outcome.anchors_found is True


def test_an_unsafe_model_action_is_overruled_not_scored_as_a_wrong_decision() -> None:
    dataset = load_dataset()
    case = next(item for item in dataset.cases if item.id == "pcm-yellow-gate")
    proposal = _proposal(
        original_text=case.message,
        structured_address={"landmarks": [{"name": "yellow gate"}]},
        requires_clarification=False,
    )

    outcome = score_case(case, proposal, _plan(case.message, proposal, language="pcm"))

    # The model was wrong about the action, but the orchestrator refuses to search a
    # landmark with no area and asks instead, so the decision itself is still correct.
    assert proposal.next_action == "search_location"
    assert outcome.decision_correct is True


def test_a_missed_decision_is_reported() -> None:
    dataset = load_dataset()
    case = next(item for item in dataset.cases if item.id == "en-utc-roundabout")
    proposal = _proposal(
        language="en",
        original_text=case.message,
        structured_address={},
        requires_clarification=True,
        next_action="ask_clarification",
    )

    # Nothing anchored, so the orchestrator asks instead of searching, but the rubric
    # says this message is searchable: the decision is what gets scored, not the model.
    outcome = score_case(case, proposal, _plan(case.message, proposal, language="en"))

    assert outcome.decision_correct is False
    assert outcome.next_action == "ask_clarification"


def test_diacritics_dropped_by_the_model_are_reported() -> None:
    dataset = load_dataset()
    case = next(item for item in dataset.cases if item.id == "yo-oja-oba")
    stripped = _proposal(
        language="yo",
        original_text="Ile mi wa leyin oja oba, Ilorin",
        structured_address={"city": "Ilorin", "neighbourhood": "Oja Oba"},
    )
    kept = stripped.model_copy(update={"original_text": case.message})

    dropped = score_case(case, stripped, _plan(case.message, stripped, language="yo"))
    preserved = score_case(case, kept, _plan(case.message, kept, language="yo"))

    assert dropped.diacritics_preserved is False
    assert preserved.diacritics_preserved is True


def test_fields_the_rubric_does_not_score_stay_none() -> None:
    dataset = load_dataset()
    case = next(item for item in dataset.cases if item.id == "en-tanke-filling-station")
    proposal = _proposal(
        language="en",
        original_text=case.message,
        structured_address={"neighbourhood": "Tanke"},
    )

    outcome = score_case(case, proposal, _plan(case.message, proposal, language="en"))

    assert case.requires_clarification is None
    assert outcome.clarification_flag_correct is None
    assert outcome.diacritics_preserved is None


def test_a_wrong_clarification_flag_is_reported() -> None:
    dataset = load_dataset()
    case = next(item for item in dataset.cases if item.id == "en-blue-building")
    proposal = _proposal(
        language="en",
        original_text=case.message,
        structured_address={"landmarks": [{"name": "blue building"}]},
        requires_clarification=False,
        next_action="search_location",
    )

    outcome = score_case(case, proposal, _plan(case.message, proposal, language="en"))

    assert case.requires_clarification is True
    assert outcome.clarification_flag_correct is False


# ---------------------------------------------------------------------------
# Running the harness
# ---------------------------------------------------------------------------


def _answer(message: str, language: str, *, requires_clarification: bool, action: str) -> dict:
    return {
        "language": language,
        "original_text": message,
        "structured_address": {},
        "missing_information": ["which place exactly"] if requires_clarification else [],
        "requires_clarification": requires_clarification,
        "confidence": 0.5,
        "intent": "provide_location",
        "next_action": action,
        "customer_response": "Which place is that?",
        "conversation_complete": False,
    }


def test_harness_runs_every_case_against_a_scripted_provider() -> None:
    dataset = load_dataset()
    scripted = [
        _answer(
            case.message,
            case.language.value,
            requires_clarification=bool(case.requires_clarification),
            action=case.next_action_any[0].value,
        )
        for case in dataset.cases
    ]
    provider = FakeLLMProvider(scripted)

    report = asyncio.run(evaluate(provider, dataset))

    assert len(report.outcomes) == len(dataset.cases)
    assert len(provider.calls) == len(dataset.cases)
    assert report.summary()["overall"]["errors"] == 0
    assert report.summary()["overall"]["language_correct"] == 1.0
    summary = report.summary()
    assert summary["provider"] == "fake"
    assert summary["overall"]["cases"] == 32
    assert summary["by_language"]["yo"]["cases"] == 8
    assert "prompt_version" in summary
    assert report.format_report().startswith("dataset wami.language_eval v1")


def test_a_timeout_is_recorded_per_case_and_does_not_stop_the_run() -> None:
    dataset = load_dataset()
    small = dataset.model_copy(update={"cases": dataset.cases[:2]}, deep=True)
    provider = FakeLLMProvider([LLMTimeoutError("model took too long")])

    report = asyncio.run(evaluate(provider, small))

    assert len(report.outcomes) == 2
    assert report.outcomes[0].error == "llm_timeout"
    assert report.outcomes[0].clean is False
    assert report.outcomes[1].error is not None
    assert report.summary()["overall"]["errors"] == 2

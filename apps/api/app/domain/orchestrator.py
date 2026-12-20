"""Central conversation orchestrator.

One decision point for the clarification dialogue (ADR-002, and section 4 of
``AI AGENT ARCHITECTURE AND TOOL SPECIFICATIONS.md``). The language model proposes; this
module decides. Everything the model proposes is checked against three rules:

1. It may only name a ``NextAction`` from the closed vocabulary. Anything else fails
   validation before reaching here.
2. It may not take a backend-only step: presenting a candidate, awaiting confirmation or
   completing verification all need evidence the model does not have (a geocoder result,
   a candidate row, an explicit customer decision). A proposal that names one is refused
   and replaced with a deterministic action, and the refusal is recorded in ``reason``.
3. Clarification is bounded. ``MAX_CLARIFICATION_QUESTIONS`` questions are allowed; on the
   next message the orchestrator escalates instead of asking again, so a customer cannot be
   trapped in a loop.

The turn plan carries no coordinates. The only coordinates in the system arrive from a
mapping provider or customer GPS and are confirmed by the customer through the confirm
endpoint, never through this module.
"""

from __future__ import annotations

import re
from collections import deque
from dataclasses import dataclass, replace

from app.domain.errors import InvalidTransition
from app.domain.location_extraction import AddressExtraction, TurnProposal
from app.domain.next_actions import (
    ACTION_STATE_TARGETS,
    BACKEND_ONLY_ACTIONS,
    NextAction,
)
from app.domain.prompts import SYSTEM_PROMPT, build_turn_prompt
from app.domain.verification import (
    AI_ALLOWED_CONVERSATION_TARGETS,
    CONVERSATION_TRANSITIONS,
    Actor,
    ConversationState,
    transition_conversation_state,
)
from app.integrations.llm.base import LLMError, LLMMessage, LLMProvider

MAX_CLARIFICATION_QUESTIONS = 3

TERMINAL_STATES: frozenset[str] = frozenset(
    {
        str(ConversationState.VERIFIED),
        str(ConversationState.COMPLETED),
        str(ConversationState.FAILED),
    }
)

TEMPLATES: dict[str, str] = {
    "clarification_default": (
        "Please describe a landmark, a street or an area close to the destination."
    ),
    "search": "Thank you. That is enough for me to look for the location now.",
    "escalate": (
        "I will pass this to a member of the team so they can help you finish the location."
    ),
    "closing": "Thank you. Your description has been saved.",
    "closed": "This conversation is closed. Ask the vendor for a new verification link.",
}

# A reply that claims confirmation, or prints a coordinate pair, is replaced with the
# template. This is a filter over the model's prose, not a proof: the real guarantee is
# that the confirm endpoint is the only writer of a confirmed address.
_CONFIRMATION_CLAIM = re.compile(
    r"\b(confirm(?:ed|s|ing)?|verif(?:y|ied|ies|ication)|location is set|all done)\b",
    re.IGNORECASE,
)
_COORDINATE_PAIR = re.compile(r"-?\d{1,3}\.\d{3,}\s*[,;]?\s*-?\d{1,3}\.\d{3,}")


@dataclass(frozen=True)
class TurnContext:
    """What the orchestrator needs to know about the conversation so far."""

    conversation_state: str
    original_description: str
    language: str = "en"
    clarifications_asked: int = 0
    asked_questions: tuple[str, ...] = ()


@dataclass(frozen=True)
class TurnPlan:
    """The outcome of one turn: what to do, what to say, and where the state goes."""

    next_action: NextAction
    conversation_state: str
    state_path: tuple[str, ...]
    customer_response: str
    extraction: AddressExtraction | None
    clarifications_asked: int
    model_used: bool
    fallback_used: bool
    reason: str
    provider: str | None = None
    model: str | None = None
    latency_ms: int | None = None
    repair_attempts: int = 0
    repair_problem: str | None = None


def normalise_question(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", text.lower()).strip()


def is_repeated_question(reply: str, asked_questions: tuple[str, ...]) -> bool:
    """True when the reply says the same thing as a question already asked."""
    candidate = normalise_question(reply)
    if not candidate:
        return False
    return any(candidate == normalise_question(previous) for previous in asked_questions)


def reply_is_safe(reply: str) -> bool:
    """Reject replies that claim confirmation or print coordinates."""
    text = (reply or "").strip()
    if not text:
        return False
    if _CONFIRMATION_CLAIM.search(text):
        return False
    return not _COORDINATE_PAIR.search(text)


def route_conversation_state(current: str, target: str) -> tuple[str, ...] | None:
    """Shortest documented path of states from ``current`` to ``target``.

    Returns the states to move through in order, ending with ``target``, or ``()`` when
    already there, or ``None`` when the state machine does not allow it. Every edge is
    checked with ``transition_conversation_state``: the AI actor is used only for the
    final step when the target is in ``AI_ALLOWED_CONVERSATION_TARGETS``; the intake steps
    in between are the system recording that a customer message arrived.
    """
    if current == target:
        return ()
    if current not in CONVERSATION_TRANSITIONS or target not in CONVERSATION_TRANSITIONS:
        return None

    queue: deque[list[str]] = deque([[current]])
    seen = {current}
    while queue:
        path = queue.popleft()
        for following in sorted(CONVERSATION_TRANSITIONS[path[-1]]):
            if following in seen:
                continue
            candidate = [*path, following]
            seen.add(following)
            if following == target:
                return _validated_steps(candidate)
            queue.append(candidate)
    return None


def _validated_steps(states: list[str]) -> tuple[str, ...] | None:
    try:
        for index in range(len(states) - 1):
            source, destination = states[index], states[index + 1]
            actor = (
                Actor.AI if destination in AI_ALLOWED_CONVERSATION_TARGETS else Actor.SYSTEM
            )
            transition_conversation_state(
                ConversationState(source), ConversationState(destination), actor=actor
            )
    except (InvalidTransition, ValueError):
        return None
    return tuple(states[1:])


def ready_to_search(proposal: TurnProposal) -> bool:
    """True only when a geocoder query would be anchored somewhere real.

    Two conditions: the model itself does not think more detail is needed, and the
    description contains a city, an area or a street. A landmark alone is not enough;
    see ``StructuredAddress.has_place_anchor``.
    """
    return (
        not proposal.requires_clarification
        and proposal.structured_address.has_place_anchor()
    )


def _derive_action(proposal: TurnProposal) -> NextAction:
    """The action the backend falls back to when the proposed one is not allowed."""
    if ready_to_search(proposal):
        return NextAction.SEARCH_LOCATION
    return NextAction.ASK_CLARIFICATION


def _clarification_reply(proposal: TurnProposal, context: TurnContext) -> str:
    model_reply = proposal.customer_response.strip()
    if reply_is_safe(model_reply) and not is_repeated_question(
        model_reply, context.asked_questions
    ):
        return model_reply

    missing = proposal.missing_information[0] if proposal.missing_information else None
    if missing:
        return f"Could you tell me a bit more about the {missing}?"
    return TEMPLATES["clarification_default"]


def _model_or_template(proposal: TurnProposal, template_key: str) -> str:
    reply = proposal.customer_response.strip()
    if reply_is_safe(reply):
        return reply
    return TEMPLATES[template_key]


def plan_turn(context: TurnContext, proposal: TurnProposal | None) -> TurnPlan:
    """Decide the next action and the reply. Pure function of context and proposal.

    ``proposal`` is None when the model was not reached or did not produce a usable
    answer; the plan then degrades to a template clarification, or to escalation once the
    clarification budget is spent.
    """
    state = str(context.conversation_state)

    if state in TERMINAL_STATES:
        return TurnPlan(
            next_action=NextAction.END_CONVERSATION,
            conversation_state=state,
            state_path=(),
            customer_response=TEMPLATES["closed"],
            extraction=None,
            clarifications_asked=context.clarifications_asked,
            model_used=False,
            fallback_used=True,
            reason="conversation_already_closed",
        )

    if proposal is None:
        return _fallback_plan(context, reason="model_unavailable")

    if context.clarifications_asked >= MAX_CLARIFICATION_QUESTIONS:
        return _finalise(
            context,
            action=NextAction.ESCALATE,
            reply=_model_or_template(proposal, "escalate"),
            reason="clarification_budget_exhausted",
            proposal=proposal,
            model_used=True,
        )

    proposed = proposal.next_action
    reason = "model_proposal_accepted"

    if proposed in BACKEND_ONLY_ACTIONS:
        action = _derive_action(proposal)
        reason = f"backend_only_action_refused:{proposed.value}"
    elif proposed is NextAction.EXTRACT_ADDRESS:
        action = _derive_action(proposal)
        reason = "extract_action_resolved"
    elif proposed is NextAction.ESCALATE and context.clarifications_asked == 0:
        action = _derive_action(proposal)
        reason = "escalation_deferred_before_any_question"
    elif proposed is NextAction.SEARCH_LOCATION and not ready_to_search(proposal):
        action = NextAction.ASK_CLARIFICATION
        address = proposal.structured_address
        if not address.is_searchable():
            reason = "search_without_searchable_evidence"
        elif not address.has_place_anchor():
            reason = "search_without_place_anchor"
        else:
            reason = "search_deferred_for_clarification"
    else:
        action = proposed

    if action is NextAction.ASK_CLARIFICATION:
        reply = _clarification_reply(proposal, context)
    elif action is NextAction.SEARCH_LOCATION:
        reply = _model_or_template(proposal, "search")
    elif action is NextAction.ESCALATE:
        reply = _model_or_template(proposal, "escalate")
    elif action is NextAction.END_CONVERSATION:
        reply = _model_or_template(proposal, "closing")
    else:  # request_gps
        reply = _model_or_template(proposal, "search")

    return _finalise(
        context,
        action=action,
        reply=reply,
        reason=reason,
        proposal=proposal,
        model_used=True,
    )


def _fallback_plan(context: TurnContext, *, reason: str) -> TurnPlan:
    if context.clarifications_asked >= MAX_CLARIFICATION_QUESTIONS:
        return _finalise(
            context,
            action=NextAction.ESCALATE,
            reply=TEMPLATES["escalate"],
            reason=f"{reason}:clarification_budget_exhausted",
            proposal=None,
            model_used=False,
        )
    return _finalise(
        context,
        action=NextAction.ASK_CLARIFICATION,
        reply=TEMPLATES["clarification_default"],
        reason=reason,
        proposal=None,
        model_used=False,
    )


def _finalise(
    context: TurnContext,
    *,
    action: NextAction,
    reply: str,
    reason: str,
    proposal: TurnProposal | None,
    model_used: bool,
) -> TurnPlan:
    state = str(context.conversation_state)
    target = ACTION_STATE_TARGETS.get(action)
    asked = context.clarifications_asked + (1 if action is NextAction.ASK_CLARIFICATION else 0)

    if target is None or target == state:
        return TurnPlan(
            next_action=action,
            conversation_state=state,
            state_path=(),
            customer_response=reply,
            extraction=proposal,
            clarifications_asked=asked,
            model_used=model_used,
            fallback_used=not model_used or proposal is None,
            reason=reason,
        )

    path = route_conversation_state(state, target)
    if path is None:
        # The current state cannot reach the target. Escalating is the only safe move
        # left: a human takes over instead of the conversation stalling.
        escalation_path = route_conversation_state(state, str(ConversationState.ESCALATED))
        return TurnPlan(
            next_action=NextAction.ESCALATE,
            conversation_state=(
                escalation_path[-1] if escalation_path else state
            ),
            state_path=escalation_path or (),
            customer_response=TEMPLATES["escalate"],
            extraction=proposal,
            clarifications_asked=asked,
            model_used=model_used,
            fallback_used=True,
            reason=f"{reason}:target_unreachable_from_{state}",
        )

    return TurnPlan(
        next_action=action,
        conversation_state=path[-1],
        state_path=path,
        customer_response=reply,
        extraction=proposal,
        clarifications_asked=asked,
        model_used=model_used,
        fallback_used=not model_used or proposal is None,
        reason=reason,
    )


async def run_turn(
    provider: LLMProvider,
    *,
    context: TurnContext,
    message: str,
) -> TurnPlan:
    """Ask the model, validate its proposal, and return the orchestrator's decision.

    A provider failure never raises out of here. It produces a plan with
    ``fallback_used=True`` and a template reply, which is what keeps the clarification
    loop alive when the model is down.
    """
    messages = [
        LLMMessage(role="system", content=SYSTEM_PROMPT),
        LLMMessage(
            role="user",
            content=build_turn_prompt(
                original_description=context.original_description,
                message=message,
                language=context.language,
                asked_questions=context.asked_questions,
            ),
        ),
    ]

    try:
        result = await provider.generate_structured(messages, TurnProposal)
    except LLMError as error:
        plan = plan_turn(context, None)
        return replace(plan, reason=f"llm_error:{error.code}:{plan.reason}")

    proposal = result.data.locked_to_message(message)
    plan = plan_turn(context, proposal)
    return replace(
        plan,
        provider=result.provider,
        model=result.model,
        latency_ms=result.latency_ms,
        repair_attempts=result.repair_attempts,
        repair_problem=result.first_problem,
    )

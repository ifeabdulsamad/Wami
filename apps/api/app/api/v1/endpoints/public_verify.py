"""Customer-facing verification flow, reached only through a scoped token.

These endpoints are public in the sense that they need no account: the token in the path
is the credential. The response is deliberately narrow. It carries the delivery reference,
the vendor's business name, the customer's first name, what the customer originally said,
and the candidates waiting for a decision. Nothing about other deliveries, no phone
numbers, no internal ids beyond the candidate ids the customer needs to choose between.

The confirm endpoint is the only place in the system that can make an address confirmed.
It requires ``confirmation: true`` in the body, and the database trigger independently
refuses the update unless a confirmed session row already exists for that address.
"""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime, timedelta
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Header, HTTPException

from app.api.deps import SessionContext, get_repository, get_verification_session
from app.core.config import Settings, get_settings
from app.domain.audit import build_audit_event
from app.domain.clues import search_queries
from app.domain.conversation import (
    asked_questions,
    clarifications_asked,
    conversation_complete,
    conversation_status_for,
    find_turn_by_idempotency_key,
)
from app.domain.location_extraction import AddressExtraction
from app.domain.orchestrator import (
    MAX_CLARIFICATION_QUESTIONS,
    TurnContext,
    TurnPlan,
    plan_turn,
    run_turn,
)
from app.domain.verification import (
    Actor,
    DeliveryStatus,
    SessionStatus,
    VerificationStatus,
    transition_delivery_status,
    transition_session_status,
    transition_verification_status,
)
from app.infra import nominatim
from app.infra.repository import Repository
from app.integrations.llm.base import LLMError
from app.integrations.llm.registry import build_llm_provider
from app.schemas.common import ApiSuccess
from app.schemas.conversation import (
    Clues,
    ConversationMessage,
    ConversationView,
    MessageRequest,
    MessageTurn,
)
from app.schemas.verification import (
    CandidateView,
    ConfirmationResult,
    ConfirmRequest,
    GpsAccepted,
    GpsSubmission,
    PublicSessionView,
    SearchResult,
)

router = APIRouter(prefix="/public/verify", tags=["public verification"])

# Documented order of states. Advancing walks this chain one documented step at a time, so
# a customer cannot be moved backwards and no transition is invented.
_ADDRESS_CHAIN: list[VerificationStatus] = [
    VerificationStatus.PENDING,
    VerificationStatus.IN_PROGRESS,
    VerificationStatus.CANDIDATE_FOUND,
    VerificationStatus.AWAITING_CONFIRMATION,
    VerificationStatus.CONFIRMED,
]

_SESSION_CHAIN: list[SessionStatus] = [
    SessionStatus.PENDING,
    SessionStatus.COLLECTING_INFORMATION,
    SessionStatus.AWAITING_GPS,
    SessionStatus.AWAITING_CONFIRMATION,
    SessionStatus.CONFIRMED,
]


def _advance_address(current: str, target: VerificationStatus) -> str:
    state = VerificationStatus(current)
    if state is target:
        return str(state)
    start = _ADDRESS_CHAIN.index(state)
    stop = _ADDRESS_CHAIN.index(target)
    if start > stop:
        raise HTTPException(
            status_code=409,
            detail=f"Address is already '{current}' and cannot move back to '{target}'",
        )
    for step in _ADDRESS_CHAIN[start + 1 : stop + 1]:
        state = transition_verification_status(
            state,
            step,
            actor=Actor.CUSTOMER,
            explicit_confirmation=step is VerificationStatus.CONFIRMED,
        )
    return str(state)


def _advance_session(current: str, target: SessionStatus) -> str:
    state = SessionStatus(current)
    if state is target:
        return str(state)
    start = _SESSION_CHAIN.index(state)
    stop = _SESSION_CHAIN.index(target)
    if start > stop:
        raise HTTPException(
            status_code=409,
            detail=(
                f"Verification session is already '{current}' "
                f"and cannot move back to '{target}'"
            ),
        )
    for step in _SESSION_CHAIN[start + 1 : stop + 1]:
        state = transition_session_status(
            state,
            step,
            actor=Actor.CUSTOMER,
            explicit_confirmation=step is SessionStatus.CONFIRMED,
        )
    return str(state)


def _advance_delivery(current: str, target: DeliveryStatus) -> str:
    """Move the delivery forward. From the customer flow the only reachable step is
    awaiting_address -> address_confirmed, and it requires a confirmed address."""
    state = DeliveryStatus(current)
    if state is target:
        return str(state)
    return str(transition_delivery_status(state, target, verified_address=True))


def _candidate_view(row: dict[str, Any]) -> CandidateView:
    return CandidateView(
        id=row["id"],
        provider=str(row["provider"]),
        formatted_address=row.get("formatted_address"),
        area_name=row.get("area_name"),
        latitude=row.get("latitude"),
        longitude=row.get("longitude"),
        source_type=str(row["source_type"]),
        match_score=float(row["match_score"]) if row.get("match_score") is not None else None,
        selected_by_customer=bool(row.get("selected_by_customer")),
    )


@router.get("/{token}", response_model=ApiSuccess[PublicSessionView])
async def get_public_session(
    ctx: Annotated[SessionContext, Depends(get_verification_session)],
    repo: Annotated[Repository, Depends(get_repository)],
) -> ApiSuccess[PublicSessionView]:
    """Everything the customer screen needs, and nothing else."""
    address = ctx.address
    vendor = await repo.get_vendor(str(ctx.delivery["vendor_id"])) or {}
    customer = ctx.delivery.get("customers") or {}
    candidates = await repo.list_candidates(str(address["id"]))

    confirmed = address["verification_status"] == VerificationStatus.CONFIRMED
    full_name = str(customer.get("full_name") or "").strip()

    return ApiSuccess(
        message="Verification session",
        data=PublicSessionView(
            reference=str(ctx.delivery["reference"]),
            vendor_name=str(vendor.get("business_name") or ""),
            customer_first_name=full_name.split(" ")[0] if full_name else "",
            session_status=str(ctx.session["session_status"]),
            language=str(customer.get("preferred_language") or "en"),
            expires_at=str(ctx.session["expires_at"]),
            original_description=str(address["original_description"]),
            verification_status=str(address["verification_status"]),
            confirmed=confirmed,
            confirmed_latitude=address.get("latitude"),
            confirmed_longitude=address.get("longitude"),
            candidates=[_candidate_view(row) for row in candidates],
        ),
    )


@router.post("/{token}/search", response_model=ApiSuccess[SearchResult])
async def search_by_description(
    ctx: Annotated[SessionContext, Depends(get_verification_session)],
    repo: Annotated[Repository, Depends(get_repository)],
) -> ApiSuccess[SearchResult]:
    """Turn the customer's own description into candidates for them to judge.

    The description is sent to the geocoder exactly as the customer wrote it. Nothing is
    cleaned up, rewritten or sent anywhere else, and the result is still only a
    suggestion: the customer chooses.
    """
    if ctx.address["verification_status"] == VerificationStatus.CONFIRMED:
        raise HTTPException(status_code=409, detail="Destination is already confirmed")
    if ctx.session["session_status"] in {
        SessionStatus.CONFIRMED,
        SessionStatus.EXPIRED,
        SessionStatus.FAILED,
    }:
        raise HTTPException(
            status_code=409,
            detail=(
                f"Verification session is '{ctx.session['session_status']}' "
                "and no longer accepts input"
            ),
        )

    settings: Settings = get_settings()
    description = str(ctx.address["original_description"])

    # Ask about the place name first, then broader wordings. The first query that returns
    # anything wins, so a vague sentence still gets a chance without hammering the API.
    results: list[dict[str, Any]] = []
    for query in search_queries(description):
        try:
            results = await nominatim.search(
                query,
                user_agent=settings.maps_user_agent,
                country_code=settings.maps_country_code,
                limit=settings.maps_search_limit,
            )
        except nominatim.GeocoderUnavailable as exc:
            raise HTTPException(
                status_code=503,
                detail="The map search did not answer. Try again in a moment.",
            ) from exc
        if results:
            break
        # Nominatim allows one request per second and we may try up to three.
        await asyncio.sleep(1.1)

    rows = nominatim.to_candidate_rows(
        results, address_id=ctx.address_id, session_id=ctx.session_id
    )

    existing = await repo.list_candidates(ctx.address_id)
    seen = {
        str(row["provider_place_id"])
        for row in existing
        if row.get("provider_place_id") is not None
    }
    fresh = [
        row
        for row in rows
        if row["provider_place_id"] is None or row["provider_place_id"] not in seen
    ]
    if fresh:
        await repo.create_candidates(fresh)

    address_status = str(ctx.address["verification_status"])
    session_status = str(ctx.session["session_status"])

    if rows:
        address_status = _advance_address(address_status, VerificationStatus.CANDIDATE_FOUND)
        if address_status != ctx.address["verification_status"]:
            await repo.update_address(ctx.address_id, {"verification_status": address_status})

        session_status = _advance_session(session_status, SessionStatus.AWAITING_CONFIRMATION)
        if session_status != ctx.session["session_status"]:
            await repo.update_session(ctx.session_id, {"session_status": session_status})

    await repo.append_audit(
        build_audit_event(
            action="candidate.search",
            entity_type="addresses",
            entity_id=ctx.address_id,
            actor_role="customer",
            metadata={"provider": nominatim.PROVIDER_NAME, "returned": len(rows)},
        )
    )

    candidates = await repo.list_candidates(ctx.address_id)
    message = (
        f"{len(rows)} possible location{'s' if len(rows) != 1 else ''} found. "
        "None of them is confirmed until you choose."
        if rows
        else "No location matched that description. You can share your position instead."
    )

    return ApiSuccess(
        message=message,
        data=SearchResult(
            provider=nominatim.PROVIDER_NAME,
            session_status=session_status,
            verification_status=address_status,
            candidates=[_candidate_view(row) for row in candidates],
            message=message,
            geocoder_candidates_found=len(rows),
        ),
    )


@router.post("/{token}/gps", status_code=201, response_model=ApiSuccess[GpsAccepted])
async def submit_gps(
    payload: GpsSubmission,
    ctx: Annotated[SessionContext, Depends(get_verification_session)],
    repo: Annotated[Repository, Depends(get_repository)],
) -> ApiSuccess[GpsAccepted]:
    """Record a consented browser GPS position as a candidate the customer can confirm."""
    if ctx.address["verification_status"] == VerificationStatus.CONFIRMED:
        raise HTTPException(status_code=409, detail="Destination is already confirmed")
    if ctx.session["session_status"] in {
        SessionStatus.CONFIRMED,
        SessionStatus.EXPIRED,
        SessionStatus.FAILED,
    }:
        raise HTTPException(
            status_code=409,
            detail=(
                f"Verification session is '{ctx.session['session_status']}' "
                "and no longer accepts input"
            ),
        )

    candidate = await repo.create_candidate(
        {
            "address_id": ctx.address_id,
            "verification_session_id": ctx.session_id,
            "provider": "browser_gps",
            "source_type": "customer_gps",
            "latitude": payload.latitude,
            "longitude": payload.longitude,
            "metadata": {"accuracy_meters": payload.accuracy_meters},
        }
    )

    address_status = _advance_address(
        str(ctx.address["verification_status"]), VerificationStatus.CANDIDATE_FOUND
    )
    if address_status != ctx.address["verification_status"]:
        await repo.update_address(ctx.address_id, {"verification_status": address_status})

    session_status = _advance_session(
        str(ctx.session["session_status"]), SessionStatus.AWAITING_CONFIRMATION
    )
    if session_status != ctx.session["session_status"]:
        await repo.update_session(ctx.session_id, {"session_status": session_status})

    await repo.append_audit(
        build_audit_event(
            action="candidate.created",
            entity_type="location_candidates",
            entity_id=str(candidate["id"]),
            actor_role="customer",
            metadata={"source_type": "customer_gps"},
        )
    )

    return ApiSuccess(
        message="Location received. Confirm it to finish.",
        data=GpsAccepted(
            candidate_id=candidate["id"],
            session_status=session_status,
            message=(
                "Your position was recorded as a candidate. "
                "It is not confirmed until you confirm it."
            ),
        ),
    )


@router.post("/{token}/confirm", response_model=ApiSuccess[ConfirmationResult])
async def confirm_candidate(
    payload: ConfirmRequest,
    ctx: Annotated[SessionContext, Depends(get_verification_session)],
    repo: Annotated[Repository, Depends(get_repository)],
) -> ApiSuccess[ConfirmationResult]:
    """Confirm one candidate. The only path to verification_status = 'confirmed'."""
    if ctx.address["verification_status"] == VerificationStatus.CONFIRMED:
        raise HTTPException(status_code=409, detail="Destination is already confirmed")

    candidate = await repo.get_candidate(str(payload.candidate_id))
    if candidate is None:
        raise HTTPException(status_code=404, detail="Candidate not found")
    if str(candidate["address_id"]) != ctx.address_id:
        raise HTTPException(status_code=409, detail="Candidate belongs to a different address")
    session_ref = candidate.get("verification_session_id")
    if session_ref and str(session_ref) != ctx.session_id:
        raise HTTPException(
            status_code=409, detail="Candidate was created by a different verification session"
        )
    if candidate.get("latitude") is None or candidate.get("longitude") is None:
        raise HTTPException(status_code=409, detail="Candidate has no coordinates to confirm")

    now = datetime.now(UTC)
    is_gps = candidate["source_type"] == "customer_gps"

    # Order matters: the address trigger requires a confirmed session to already exist.
    session_status = _advance_session(str(ctx.session["session_status"]), SessionStatus.CONFIRMED)
    await repo.update_session(
        ctx.session_id,
        {
            "session_status": session_status,
            "customer_confirmed": True,
            "confirmed_at": now.isoformat(),
            "confirmed_by_channel": "web",
        },
    )

    await repo.update_candidate(str(candidate["id"]), {"selected_by_customer": True})

    address_status = _advance_address(
        str(ctx.address["verification_status"]), VerificationStatus.CONFIRMED
    )
    address_patch: dict[str, Any] = {
        "verification_status": address_status,
        "latitude": candidate["latitude"],
        "longitude": candidate["longitude"],
        "precision_type": "gps" if is_gps else "unknown",
        "source": "customer_gps" if is_gps else "geocoder",
        "confirmed_provider": candidate["provider"],
        "confirmed_place_id": candidate.get("provider_place_id"),
        "confirmed_candidate_id": str(candidate["id"]),
        "coords_cached_at": now.isoformat(),
        # Google-derived coordinates expire after 30 days. A customer's own GPS pin does not.
        "coords_expires_at": None if is_gps else (now + timedelta(days=30)).isoformat(),
    }
    await repo.update_address(ctx.address_id, address_patch)

    delivery_status = _advance_delivery(
        str(ctx.delivery["status"]), DeliveryStatus.ADDRESS_CONFIRMED
    )
    if delivery_status != ctx.delivery["status"]:
        await repo.update_delivery(ctx.delivery_id, {"status": delivery_status})

    await repo.append_audit(
        build_audit_event(
            action="address.confirmed",
            entity_type="addresses",
            entity_id=ctx.address_id,
            actor_role="customer",
            metadata={
                "candidate_id": str(candidate["id"]),
                "source_type": str(candidate["source_type"]),
                "channel": "web",
            },
        )
    )

    return ApiSuccess(
        message="Destination confirmed",
        data=ConfirmationResult(
            reference=str(ctx.delivery["reference"]),
            address_id=ctx.address_id,
            verification_status=address_status,
            delivery_status=delivery_status,
            latitude=float(candidate["latitude"]),
            longitude=float(candidate["longitude"]),
            confirmed_candidate_id=candidate["id"],
        ),
    )


# -- conversation ---------------------------------------------------------


def _clues_view(extraction: AddressExtraction | None) -> Clues | None:
    """The textual clues the model extracted. Never coordinates: the schema has none."""
    if extraction is None:
        return None
    address = extraction.structured_address
    return Clues(
        state=address.state,
        city=address.city,
        neighbourhood=address.neighbourhood,
        street=address.street,
        landmarks=[landmark.name for landmark in address.landmarks],
        directions=list(address.directions),
        searchable=address.is_searchable(),
        has_place_anchor=address.has_place_anchor(),
    )


def _replay_turn(
    recorded: dict[str, Any] | None, history: list[dict[str, Any]]
) -> MessageTurn | None:
    """Rebuild the response for an already-recorded idempotency key.

    The reply text is read back from ``messages`` by id: ``ai_events`` stores the decision
    and the ids, never the customer's or the assistant's words. A recorded turn whose
    message rows are missing is not replayable, so the caller records the message as new
    instead of failing.
    """
    if recorded is None:
        return None
    output = recorded.get("output_data") or {}
    by_id = {str(row.get("id")): row for row in history}
    assistant_row = by_id.get(str(output.get("assistant_message_id")))
    customer_row = by_id.get(str(output.get("customer_message_id")))
    if assistant_row is None or customer_row is None:
        return None

    state = str(output["conversation_state"])
    return MessageTurn(
        conversation_id="00000000-0000-0000-0000-000000000000",
        customer_message_id=str(customer_row["id"]),
        assistant_message_id=str(assistant_row["id"]),
        reply=str(assistant_row["content"]),
        next_action=str(output["next_action"]),
        conversation_state=state,
        conversation_status=conversation_status_for(state),
        language=str(output.get("language") or "en"),
        clarifications_asked=int(output.get("clarifications_asked") or 0),
        clarification_limit=MAX_CLARIFICATION_QUESTIONS,
        conversation_complete=conversation_complete(state),
        clues=output.get("clues"),
        provider=recorded.get("provider") or output.get("provider"),
        model=recorded.get("model") or output.get("model"),
        fallback_used=bool(output.get("fallback_used")),
        duplicate=True,
    )


def _refuse_closed_flow(ctx: SessionContext) -> None:
    """Reject a message once the destination is confirmed or the session is closed."""
    if ctx.address["verification_status"] == VerificationStatus.CONFIRMED:
        raise HTTPException(status_code=409, detail="Destination is already confirmed")
    if ctx.session["session_status"] in {
        SessionStatus.CONFIRMED,
        SessionStatus.EXPIRED,
        SessionStatus.FAILED,
    }:
        raise HTTPException(
            status_code=409,
            detail=(
                f"Verification session is '{ctx.session['session_status']}' "
                "and no longer accepts input"
            ),
        )


@router.post("/{token}/messages", status_code=201, response_model=ApiSuccess[MessageTurn])
async def submit_message(
    payload: MessageRequest,
    ctx: Annotated[SessionContext, Depends(get_verification_session)],
    repo: Annotated[Repository, Depends(get_repository)],
    settings: Annotated[Settings, Depends(get_settings)],
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
) -> ApiSuccess[MessageTurn]:
    """One customer message in, one assistant reply out.

    The model proposes, this endpoint records. The customer's words are stored as written
    and never rewritten by the model (``original_text`` is locked to the message). The
    reply is the orchestrator's, not the model's, and the conversation state only moves
    along the documented edges. Nothing here can confirm an address: that remains
    ``POST /{token}/confirm``.

    ``Idempotency-Key`` makes a retried request safe: a repeat of the same key returns the
    recorded turn instead of calling the model again.
    """
    _refuse_closed_flow(ctx)

    conversation = await repo.get_active_conversation(ctx.session_id)
    if conversation is None:
        customer = ctx.delivery.get("customers") or {}
        conversation = await repo.create_conversation(
            delivery_id=ctx.delivery_id,
            customer_id=str(ctx.delivery["customer_id"]),
            verification_session_id=ctx.session_id,
            language=str(customer.get("preferred_language") or "en"),
        )

    conversation_id = str(conversation["id"])
    history = await repo.list_messages(conversation_id)
    events = await repo.list_ai_events(conversation_id)

    replay = _replay_turn(find_turn_by_idempotency_key(events, idempotency_key), history)
    if replay is not None:
        return ApiSuccess(
            message="Message already recorded",
            data=replay.model_copy(update={"conversation_id": conversation_id}),
        )

    context = TurnContext(
        conversation_state=str(conversation["current_state"]),
        original_description=str(ctx.address["original_description"]),
        language=str(conversation.get("language") or "en"),
        clarifications_asked=clarifications_asked(events),
        asked_questions=asked_questions(history),
    )

    customer_message = await repo.create_message(
        {
            "conversation_id": conversation_id,
            "sender": "customer",
            "content": payload.content,
            "language": context.language,
            "input_type": payload.input_type,
        }
    )

    plan, provider_name, model_name = await _decide_turn(
        settings, context=context, message=payload.content
    )

    state = plan.conversation_state
    status = conversation_status_for(state)
    reply_language = _reply_language(plan, context.language)

    patch: dict[str, Any] = {"current_state": state, "status": status}
    if reply_language != context.language:
        patch["language"] = reply_language
    if status != "active":
        patch["ended_at"] = datetime.now(UTC).isoformat()
    await repo.update_conversation(conversation_id, patch)

    assistant_message = await repo.create_message(
        {
            "conversation_id": conversation_id,
            "sender": "assistant",
            "content": plan.customer_response,
            "language": reply_language,
            "input_type": "text",
        }
    )

    clues = _clues_view(plan.extraction)
    complete = conversation_complete(state)

    # ai_events is the audit record of the turn: what the model was given, what the
    # orchestrator decided, and how long it took. No message text is copied in here: the
    # reply lives in `messages` and a replay reads it back by id.
    await repo.append_ai_event(
        {
            "conversation_id": conversation_id,
            "event_type": "turn",
            "provider": plan.provider or provider_name,
            "model": plan.model or model_name,
            "input_summary": {
                "idempotency_key": idempotency_key,
                "input_type": payload.input_type,
                "message_chars": len(payload.content),
                "clarifications_asked_before": context.clarifications_asked,
            },
            "output_data": {
                "next_action": str(plan.next_action),
                "conversation_state": state,
                "state_path": list(plan.state_path),
                "reason": plan.reason,
                "model_used": plan.model_used,
                "fallback_used": plan.fallback_used,
                "repair_attempts": plan.repair_attempts,
                "repair_problem": plan.repair_problem,
                "clarifications_asked": plan.clarifications_asked,
                "conversation_complete": complete,
                "language": reply_language,
                "customer_message_id": str(customer_message["id"]),
                "assistant_message_id": str(assistant_message["id"]),
                "clues": clues.model_dump() if clues else None,
            },
            "latency_ms": plan.latency_ms,
            "success": plan.model_used,
            "error_code": None if plan.model_used else plan.reason,
        }
    )

    if str(ctx.session["session_status"]) == "pending":
        session_status = _advance_session(
            str(ctx.session["session_status"]), SessionStatus.COLLECTING_INFORMATION
        )
        await repo.update_session(ctx.session_id, {"session_status": session_status})

    await repo.append_audit(
        build_audit_event(
            action="conversation.message",
            entity_type="conversations",
            entity_id=conversation_id,
            actor_role="customer",
            metadata={
                "next_action": str(plan.next_action),
                "conversation_state": state,
                "model_used": plan.model_used,
            },
        )
    )

    return ApiSuccess(
        message="Turn recorded",
        data=MessageTurn(
            conversation_id=conversation_id,
            customer_message_id=str(customer_message["id"]),
            assistant_message_id=str(assistant_message["id"]),
            reply=plan.customer_response,
            next_action=str(plan.next_action),
            conversation_state=state,
            conversation_status=status,
            language=reply_language,
            clarifications_asked=plan.clarifications_asked,
            clarification_limit=MAX_CLARIFICATION_QUESTIONS,
            conversation_complete=complete,
            clues=clues,
            provider=plan.provider or provider_name,
            model=plan.model or model_name,
            fallback_used=plan.fallback_used,
        ),
    )


@router.get("/{token}/messages", response_model=ApiSuccess[ConversationView])
async def get_conversation(
    ctx: Annotated[SessionContext, Depends(get_verification_session)],
    repo: Annotated[Repository, Depends(get_repository)],
) -> ApiSuccess[ConversationView]:
    """The conversation so far, in the order the customer and assistant said it."""
    conversation = await repo.get_active_conversation(ctx.session_id)
    if conversation is None:
        raise HTTPException(
            status_code=404, detail="No conversation yet for this verification link"
        )

    conversation_id = str(conversation["id"])
    history = await repo.list_messages(conversation_id)
    state = str(conversation["current_state"])

    return ApiSuccess(
        message="Conversation",
        data=ConversationView(
            conversation_id=conversation_id,
            current_state=state,
            status=str(conversation["status"]),
            language=str(conversation.get("language") or "en"),
            conversation_complete=conversation_complete(state),
            messages=[
                ConversationMessage(
                    id=str(row["id"]),
                    sender=str(row["sender"]),
                    content=str(row["content"]),
                    language=row.get("language"),
                    input_type=str(row.get("input_type") or "text"),
                    created_at=str(row["created_at"]),
                )
                for row in history
            ],
        ),
    )


async def _decide_turn(
    settings: Settings, *, context: TurnContext, message: str
) -> tuple[TurnPlan, str | None, str | None]:
    """Run the orchestrator for one turn. A missing provider degrades, never raises.

    ``run_turn`` already turns a provider failure into a template plan. This only covers
    the earlier failure: no provider configured at all, which must still store the
    customer's message and answer with the fallback clarification.
    """
    try:
        provider = build_llm_provider(settings)
    except LLMError:
        plan = plan_turn(context, None)
        return plan, None, None

    plan = await run_turn(provider, context=context, message=message)
    return plan, plan.provider, plan.model


def _reply_language(plan: TurnPlan, fallback: str) -> str:
    """The language to record for the reply: what the customer used, if we know it."""
    if plan.extraction is not None:
        return str(plan.extraction.language)
    return fallback



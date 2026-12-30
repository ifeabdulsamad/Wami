"""Vendor-side verification session endpoints.

Starting a session issues a scoped customer token. The raw token appears once, in the
link, and never in the database, the audit log or a log line. Any earlier unconfirmed
session for the same address is revoked first, so an old link stops working the moment a
new one is issued.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query

from app.api.deps import VendorContext, get_current_vendor, get_repository
from app.core.config import Settings, get_settings
from app.domain.audit import build_audit_event
from app.domain.tokens import generate_verification_token
from app.domain.verification import (
    Actor,
    VerificationStatus,
    transition_verification_status,
)
from app.infra.repository import Repository
from app.schemas.common import ApiSuccess
from app.schemas.verification import (
    EscalateResult,
    SessionCreated,
    VerificationHistoryItem,
    VerificationHistoryList,
)

router = APIRouter(prefix="/deliveries", tags=["verification"])
session_router = APIRouter(prefix="/verification", tags=["verification"])


@router.post(
    "/{delivery_id}/verification-sessions",
    status_code=201,
    response_model=ApiSuccess[SessionCreated],
)
async def create_verification_session(
    delivery_id: str,
    vendor: Annotated[VendorContext, Depends(get_current_vendor)],
    repo: Annotated[Repository, Depends(get_repository)],
) -> ApiSuccess[SessionCreated]:
    """Issue a fresh customer verification link for a delivery."""
    delivery = await repo.get_delivery(delivery_id)
    if delivery is None or str(delivery["vendor_id"]) != vendor.vendor_id:
        raise HTTPException(status_code=404, detail="Delivery not found")

    address = delivery.get("addresses") or {}
    if not address:
        raise HTTPException(status_code=409, detail="Delivery has no address")
    if address["verification_status"] == VerificationStatus.CONFIRMED:
        raise HTTPException(status_code=409, detail="Destination is already confirmed")

    settings: Settings = get_settings()
    pepper = settings.verification_token_pepper
    if not pepper:
        raise HTTPException(status_code=503, detail="Verification tokens are not configured")

    now = datetime.now(UTC)

    # A new link invalidates the old one. Historical rows stay for the audit trail.
    for existing in await repo.list_active_sessions(str(address["id"])):
        if not existing.get("customer_confirmed"):
            await repo.update_session(str(existing["id"]), {"revoked_at": now.isoformat()})

    token = generate_verification_token(pepper)
    expires_at = now + timedelta(hours=settings.verification_link_ttl_hours)

    session = await repo.create_verification_session(
        delivery_id=str(delivery["id"]),
        address_id=str(address["id"]),
        token_hash=token.token_hash,
        token_prefix=token.token_prefix,
        expires_at=expires_at.isoformat(),
        session_status="collecting_information",
    )

    if address["verification_status"] != VerificationStatus.IN_PROGRESS:
        new_status = transition_verification_status(
            VerificationStatus(address["verification_status"]),
            VerificationStatus.IN_PROGRESS,
            actor=Actor.VENDOR,
        )
        await repo.update_address(str(address["id"]), {"verification_status": new_status})

    await repo.append_audit(
        build_audit_event(
            action="verification_session.created",
            entity_type="verification_sessions",
            entity_id=str(session["id"]),
            actor_role="vendor",
            actor_id=vendor.profile_id,
            metadata={"token_prefix": token.token_prefix},
        )
    )

    base = settings.verification_link_base_url.rstrip("/")
    return ApiSuccess(
        message="Verification session created",
        data=SessionCreated(
            session_id=session["id"],
            session_status=session["session_status"],
            expires_at=str(session["expires_at"]),
            verify_url=f"{base}/verify/{token.raw_token}",
        ),
    )


def _history_item(row: dict) -> VerificationHistoryItem:
    delivery = row.get("deliveries") or {}
    customer = delivery.get("customers") or {}
    address = delivery.get("addresses") or {}
    return VerificationHistoryItem(
        id=row["id"],
        delivery_id=row["delivery_id"],
        delivery_reference=str(delivery.get("reference") or ""),
        customer_name=str(customer.get("full_name") or "Customer"),
        original_description=str(address.get("original_description") or ""),
        verification_status=str(address.get("verification_status") or "pending"),
        session_status=str(row.get("session_status") or "pending"),
        verification_method=str(row.get("verification_method") or "web"),
        token_prefix=str(row.get("token_prefix") or ""),
        customer_confirmed=bool(row.get("customer_confirmed", False)),
        confirmed_by_channel=row.get("confirmed_by_channel"),
        confirmed_at=str(row["confirmed_at"]) if row.get("confirmed_at") else None,
        expires_at=str(row["expires_at"]),
        revoked_at=str(row["revoked_at"]) if row.get("revoked_at") else None,
        created_at=str(row["created_at"]),
    )


@session_router.get("/history", response_model=ApiSuccess[VerificationHistoryList])
async def list_verification_history(
    vendor: Annotated[VendorContext, Depends(get_current_vendor)],
    repo: Annotated[Repository, Depends(get_repository)],
    session_status: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> ApiSuccess[VerificationHistoryList]:
    """Session-by-session verification attempt log for the calling vendor."""
    rows = await repo.list_verification_sessions_for_vendor(
        vendor.vendor_id,
        session_status=session_status,
        limit=limit,
        offset=offset,
    )
    items = [_history_item(row) for row in rows]
    return ApiSuccess(
        message="Verification history",
        data=VerificationHistoryList(items=items, limit=limit, offset=offset),
        meta={"count": len(items), "limit": limit, "offset": offset},
    )


@session_router.post(
    "/sessions/{session_id}/escalate",
    response_model=ApiSuccess[EscalateResult],
)
async def escalate_verification_session(
    session_id: str,
    vendor: Annotated[VendorContext, Depends(get_current_vendor)],
    repo: Annotated[Repository, Depends(get_repository)],
) -> ApiSuccess[EscalateResult]:
    """Escalate an unresolved verification session to needs_review."""
    session = await repo.get_session(session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Verification session not found")

    delivery = await repo.get_delivery(str(session["delivery_id"]))
    if delivery is None or str(delivery["vendor_id"]) != vendor.vendor_id:
        raise HTTPException(status_code=404, detail="Verification session not found")

    if session.get("customer_confirmed") or str(session.get("session_status")) == "confirmed":
        raise HTTPException(status_code=409, detail="Confirmed sessions cannot be escalated")
    if str(session.get("session_status")) == "escalated":
        raise HTTPException(status_code=409, detail="Session is already escalated")

    address = delivery.get("addresses") or {}
    current_ver = VerificationStatus(str(address.get("verification_status") or "pending"))
    if current_ver == VerificationStatus.CONFIRMED:
        raise HTTPException(status_code=409, detail="Address is already confirmed")

    next_ver = (
        VerificationStatus.NEEDS_REVIEW
        if current_ver == VerificationStatus.NEEDS_REVIEW
        else transition_verification_status(
            current_ver, VerificationStatus.NEEDS_REVIEW, actor=Actor.VENDOR
        )
    )

    await repo.update_session(session_id, {"session_status": "escalated"})
    if next_ver != current_ver:
        await repo.update_address(str(address["id"]), {"verification_status": str(next_ver)})

    await repo.append_audit(
        build_audit_event(
            action="verification_session.escalated",
            entity_type="verification_sessions",
            entity_id=session_id,
            actor_role="vendor",
            actor_id=vendor.profile_id,
            metadata={"delivery_id": str(delivery["id"])},
        )
    )

    return ApiSuccess(
        message="Verification session escalated",
        data=EscalateResult(
            session_id=session["id"],
            session_status="escalated",
            verification_status=str(next_ver),
        ),
    )

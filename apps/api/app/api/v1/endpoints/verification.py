"""Vendor-side verification session endpoints.

Starting a session issues a scoped customer token. The raw token appears once, in the
link, and never in the database, the audit log or a log line. Any earlier unconfirmed
session for the same address is revoked first, so an old link stops working the moment a
new one is issued.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException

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
from app.schemas.verification import SessionCreated

router = APIRouter(prefix="/deliveries", tags=["verification"])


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

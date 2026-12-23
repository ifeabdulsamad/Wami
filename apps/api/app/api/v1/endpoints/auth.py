"""Authentication endpoints.

``GET /api/v1/auth/me`` is the only endpoint here. It reports who the API thinks the
caller is, which is what the web app uses after sign in to decide whether the account
still needs to register a business.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.deps import Actor, get_current_actor
from app.schemas.auth import AuthMe, RiderPublic, VendorPublic
from app.schemas.common import ApiSuccess

router = APIRouter(prefix="/auth", tags=["auth"])


@router.get("/me", response_model=ApiSuccess[AuthMe])
async def me(actor: Annotated[Actor, Depends(get_current_actor)]) -> ApiSuccess[AuthMe]:
    """Return the authenticated profile and, when present, its vendor or rider row."""
    profile = actor.profile
    vendor = actor.vendor
    rider = actor.rider
    return ApiSuccess(
        message="Authenticated",
        data=AuthMe(
            id=str(profile["id"]),
            full_name=str(profile.get("full_name") or ""),
            email=profile.get("email") or (actor.user.email if actor.user else None),
            role=str(profile.get("role") or ""),
            preferred_language=str(profile.get("preferred_language") or "en"),
            is_active=bool(profile.get("is_active", True)),
            identity_source=actor.identity_source,
            vendor=(
                VendorPublic(
                    id=str(vendor["id"]),
                    business_name=str(vendor.get("business_name") or ""),
                    business_phone=vendor.get("business_phone"),
                    business_email=vendor.get("business_email"),
                    business_address=vendor.get("business_address"),
                    default_language=str(vendor.get("default_language") or "en"),
                    is_active=bool(vendor.get("is_active", True)),
                )
                if vendor
                else None
            ),
            rider=(
                RiderPublic(
                    id=str(rider["id"]),
                    vehicle_type=rider.get("vehicle_type"),
                    availability_status=str(rider.get("availability_status") or "offline"),
                    is_active=bool(rider.get("is_active", True)),
                )
                if rider
                else None
            ),
        ),
    )

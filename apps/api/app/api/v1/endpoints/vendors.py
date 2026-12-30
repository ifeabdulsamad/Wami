"""Vendor onboarding.

``POST /api/v1/vendors`` completes registration for a signed up account: it creates the
``profiles`` row that mirrors the auth user (if it does not exist yet) and the ``vendors``
row that makes the account a tenant. Both inserts run with the server key, so the ids come
from the verified token, never from the request body.

The two inserts are not in a transaction. If the vendor insert fails the profile row
remains, and a retry finds the existing profile and creates only the vendor row, so the
state heals instead of blocking the account.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException

from app.api.deps import VendorContext, get_auth_user, get_current_vendor, get_repository
from app.domain.audit import build_audit_event
from app.infra.postgrest import PostgrestError
from app.infra.repository import Repository
from app.infra.supabase_auth import AuthUser
from app.schemas.auth import VendorCreateRequest, VendorPublic, VendorUpdateRequest
from app.schemas.common import ApiSuccess

router = APIRouter(prefix="/vendors", tags=["vendors"])


def _public(vendor: dict) -> VendorPublic:
    return VendorPublic(
        id=str(vendor["id"]),
        business_name=str(vendor.get("business_name") or ""),
        business_phone=vendor.get("business_phone"),
        business_email=vendor.get("business_email"),
        business_address=vendor.get("business_address"),
        default_language=str(vendor.get("default_language") or "en"),
        is_active=bool(vendor.get("is_active", True)),
    )


@router.post("", status_code=201, response_model=ApiSuccess[VendorPublic])
async def create_vendor(
    payload: VendorCreateRequest,
    user: Annotated[AuthUser, Depends(get_auth_user)],
    repo: Annotated[Repository, Depends(get_repository)],
) -> ApiSuccess[VendorPublic]:
    """Register the calling account as a vendor business."""
    profile = await repo.get_profile(user.id)
    if profile is None:
        full_name = user.full_name or payload.full_name
        if not full_name:
            raise HTTPException(
                status_code=400,
                detail="full_name is required when the account has no profile yet",
            )
        try:
            profile = await repo.create_profile(
                profile_id=user.id,
                full_name=full_name,
                email=user.email or payload.business_email,
                phone_number=payload.business_phone,
                role="vendor",
            )
        except PostgrestError as error:
            if error.code != "23505":
                raise
            profile = await repo.get_profile(user.id)
            if profile is None:
                raise

    if profile.get("role") != "vendor":
        raise HTTPException(
            status_code=403, detail="Only vendor accounts can register a vendor business"
        )
    if not profile.get("is_active", True):
        raise HTTPException(status_code=403, detail="This account is disabled")

    existing = await repo.get_vendor_by_profile(user.id)
    if existing is not None:
        raise HTTPException(
            status_code=409, detail="A vendor business already exists for this account"
        )

    vendor = await repo.create_vendor(
        profile_id=user.id,
        business_name=payload.business_name,
        business_phone=payload.business_phone,
        business_email=payload.business_email or user.email,
        business_address=payload.business_address,
        default_language=payload.default_language,
    )

    await repo.append_audit(
        build_audit_event(
            action="vendor.registered",
            entity_type="vendors",
            entity_id=str(vendor["id"]),
            actor_role="vendor",
            actor_id=str(profile["id"]),
            metadata={"default_language": payload.default_language},
        )
    )

    return ApiSuccess(message="Vendor registered", data=_public(vendor))


@router.get("/me", response_model=ApiSuccess[VendorPublic])
async def get_own_vendor(
    vendor: Annotated[VendorContext, Depends(get_current_vendor)],
) -> ApiSuccess[VendorPublic]:
    """Return the calling vendor's business profile."""
    return ApiSuccess(message="Vendor profile", data=_public(vendor.vendor))


@router.patch("/me", response_model=ApiSuccess[VendorPublic])
async def update_own_vendor(
    payload: VendorUpdateRequest,
    vendor: Annotated[VendorContext, Depends(get_current_vendor)],
    repo: Annotated[Repository, Depends(get_repository)],
) -> ApiSuccess[VendorPublic]:
    """Update the calling vendor's business details."""
    patch = payload.model_dump(exclude_unset=True)
    if not patch:
        raise HTTPException(status_code=400, detail="No vendor fields provided to update")

    updated_rows = await repo.update_vendor(vendor.vendor_id, patch)
    updated = updated_rows[0] if updated_rows else {**vendor.vendor, **patch}

    await repo.append_audit(
        build_audit_event(
            action="vendor.updated",
            entity_type="vendors",
            entity_id=vendor.vendor_id,
            actor_role="vendor",
            actor_id=vendor.profile_id,
            metadata={"fields": sorted(patch.keys())},
        )
    )

    return ApiSuccess(message="Vendor profile updated", data=_public(updated))

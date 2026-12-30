"""Profile self-service endpoints."""

from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException

from app.api.deps import Actor, get_current_actor, get_repository
from app.domain.audit import build_audit_event
from app.infra.repository import Repository
from app.schemas.auth import ProfilePublic, ProfileUpdateRequest
from app.schemas.common import ApiSuccess

router = APIRouter(prefix="/profiles", tags=["profiles"])


def _public(profile: dict[str, Any]) -> ProfilePublic:
    return ProfilePublic(
        id=str(profile["id"]),
        full_name=str(profile.get("full_name") or ""),
        email=profile.get("email"),
        phone_number=profile.get("phone_number"),
        role=str(profile.get("role") or ""),
        preferred_language=str(profile.get("preferred_language") or "en"),
        is_active=bool(profile.get("is_active", True)),
    )


@router.patch("/me", response_model=ApiSuccess[ProfilePublic])
async def update_own_profile(
    payload: ProfileUpdateRequest,
    actor: Annotated[Actor, Depends(get_current_actor)],
    repo: Annotated[Repository, Depends(get_repository)],
) -> ApiSuccess[ProfilePublic]:
    """Update the caller's own name, phone number, or preferred language."""
    patch = payload.model_dump(exclude_unset=True)
    if not patch:
        raise HTTPException(status_code=400, detail="No profile fields provided to update")

    updated_rows = await repo.update_profile(str(actor.profile["id"]), patch)
    updated = updated_rows[0] if updated_rows else {**actor.profile, **patch}

    await repo.append_audit(
        build_audit_event(
            action="profile.updated",
            entity_type="profiles",
            entity_id=str(actor.profile["id"]),
            actor_role=str(actor.profile.get("role") or "vendor"),
            actor_id=str(actor.profile["id"]),
            metadata={"fields": sorted(patch.keys())},
        )
    )

    return ApiSuccess(message="Profile updated", data=_public(updated))

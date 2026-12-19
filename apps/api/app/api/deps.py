"""Request dependencies: database access, caller identity, and verification tokens.

Identity is the interesting one. T-005 (Supabase authentication) is not built, so the
caller is resolved from development configuration instead of a verified JWT. That path
is closed unless DEV_AUTH_BYPASS is on *and* APP_ENV is development, and it refuses to
start the lookup without an explicit profile id, so it cannot silently pick a user.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from fastapi import Depends, Header, HTTPException

from app.core.config import Settings, get_settings
from app.domain.tokens import hash_token, is_token_usable
from app.infra.postgrest import PostgrestClient
from app.infra.repository import Repository


@dataclass(frozen=True)
class VendorContext:
    """The authenticated vendor. Only what the endpoints need."""

    profile: dict[str, Any]
    vendor: dict[str, Any]

    @property
    def profile_id(self) -> str:
        return str(self.profile["id"])

    @property
    def vendor_id(self) -> str:
        return str(self.vendor["id"])


@dataclass(frozen=True)
class SessionContext:
    """A verification session reached through its scoped token."""

    session: dict[str, Any]
    delivery: dict[str, Any]
    address: dict[str, Any]

    @property
    def session_id(self) -> str:
        return str(self.session["id"])

    @property
    def address_id(self) -> str:
        return str(self.session["address_id"])

    @property
    def delivery_id(self) -> str:
        return str(self.session["delivery_id"])


def get_repository() -> Repository:
    """Build a repository for this request, or fail loudly if the database is missing."""
    settings: Settings = get_settings()
    if (
        not settings.database_configured
        or not settings.supabase_url
        or not settings.supabase_service_role_key
    ):
        raise HTTPException(status_code=503, detail="Database is not configured")
    return Repository(PostgrestClient(settings.supabase_url, settings.supabase_service_role_key))


async def get_current_vendor(
    x_dev_profile_id: str | None = Header(default=None, alias="X-Dev-Profile-Id"),
    repo: Repository = Depends(get_repository),
) -> VendorContext:
    """Resolve the calling vendor.

    Returns 401 with a clear message while JWT verification is unimplemented, rather
    than pretending an unauthenticated caller is a vendor.
    """
    settings: Settings = get_settings()
    if not (settings.dev_auth_bypass and settings.app_env == "development"):
        raise HTTPException(
            status_code=401,
            detail=(
                "Authentication is not implemented yet. "
                "Set DEV_AUTH_BYPASS to use the development vendor."
            ),
        )

    profile_id = x_dev_profile_id or settings.dev_vendor_profile_id
    if not profile_id:
        raise HTTPException(
            status_code=500,
            detail="DEV_VENDOR_PROFILE_ID is not configured for the development bypass",
        )

    profile = await repo.get_profile(profile_id)
    if profile is None:
        raise HTTPException(status_code=403, detail="Development vendor profile does not exist")
    vendor = await repo.get_vendor_by_profile(profile_id)
    if vendor is None:
        raise HTTPException(status_code=403, detail="Development profile is not a vendor")
    return VendorContext(profile=profile, vendor=vendor)


async def get_verification_session(
    token: str,
    repo: Repository = Depends(get_repository),
) -> SessionContext:
    """Resolve a scoped customer token to its session, delivery and address."""
    settings: Settings = get_settings()
    pepper = settings.verification_token_pepper
    if not pepper:
        raise HTTPException(status_code=503, detail="Verification tokens are not configured")

    session = await repo.get_session_by_hash(hash_token(token, pepper))
    if session is None:
        raise HTTPException(status_code=404, detail="Verification link is not valid")

    expires_at = datetime.fromisoformat(str(session["expires_at"]))
    revoked_at = session.get("revoked_at")
    usable = is_token_usable(
        expires_at=expires_at,
        revoked_at=datetime.fromisoformat(str(revoked_at)) if revoked_at else None,
        now=datetime.now(expires_at.tzinfo),
    )
    if not usable:
        raise HTTPException(status_code=410, detail="Verification link has expired or was revoked")

    delivery = await repo.get_delivery(str(session["delivery_id"]))
    if delivery is None:
        raise HTTPException(status_code=404, detail="Verification link is not valid")
    address = delivery.get("addresses") or {}
    if not address:
        raise HTTPException(status_code=404, detail="Verification link is not valid")

    return SessionContext(session=session, delivery=delivery, address=address)

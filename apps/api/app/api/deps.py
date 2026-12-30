"""Request dependencies: database access, caller identity, and verification tokens.

Identity now has two sources, in this order:

1. ``Authorization: Bearer <supabase access token>``, verified against GoTrue by
   ``app.infra.supabase_auth``. This is the real path (T-005).
2. The development bypass, only when ``DEV_AUTH_BYPASS=true`` *and*
   ``APP_ENV=development``, resolving the caller from ``DEV_VENDOR_PROFILE_ID``.

A request that carries an Authorization header never falls through to the bypass: a bad
token is a 401 even in development, otherwise a broken client would silently become the
dev vendor. The bypass is kept because the vendor and customer screens were built before
auth existed; it is refused outside development and can be switched off with one flag.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Annotated, Any, Literal

from fastapi import Depends, Header, HTTPException

from app.core.config import Settings, get_settings
from app.domain.tokens import hash_token, is_token_usable
from app.infra.postgrest import PostgrestClient
from app.infra.repository import Repository
from app.infra.supabase_auth import (
    AuthUnavailableError,
    AuthUser,
    InvalidTokenError,
    verify_access_token,
)

IdentitySource = Literal["access_token", "development_bypass"]


@dataclass(frozen=True)
class Actor:
    """A resolved caller: verified auth user (when present) plus database rows."""

    profile: dict[str, Any]
    vendor: dict[str, Any] | None
    rider: dict[str, Any] | None
    identity_source: IdentitySource
    user: AuthUser | None = None


@dataclass(frozen=True)
class VendorContext:
    """The authenticated vendor. Only what the endpoints need."""

    profile: dict[str, Any]
    vendor: dict[str, Any]
    identity_source: IdentitySource = "development_bypass"

    @property
    def profile_id(self) -> str:
        return str(self.profile["id"])

    @property
    def vendor_id(self) -> str:
        return str(self.vendor["id"])


@dataclass(frozen=True)
class RiderContext:
    """The authenticated rider. Only what the rider endpoints need."""

    profile: dict[str, Any]
    rider: dict[str, Any]
    identity_source: IdentitySource = "development_bypass"

    @property
    def profile_id(self) -> str:
        return str(self.profile["id"])

    @property
    def rider_id(self) -> str:
        return str(self.rider["id"])


@dataclass(frozen=True)
class AdminContext:
    """The authenticated platform administrator."""

    profile: dict[str, Any]
    identity_source: IdentitySource = "access_token"

    @property
    def profile_id(self) -> str:
        return str(self.profile["id"])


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


def bearer_token(authorization: str | None) -> str | None:
    """Return the token from an ``Authorization: Bearer`` header, or None.

    A header that is present but not a Bearer credential raises 401 rather than being
    ignored, so a misconfigured client cannot silently hit the development bypass.
    """
    if authorization is None:
        return None
    scheme, _, credentials = authorization.strip().partition(" ")
    if scheme.lower() != "bearer":
        raise HTTPException(
            status_code=401,
            detail="Authorization header must use the Bearer scheme",
        )
    token = credentials.strip()
    if not token:
        raise HTTPException(status_code=401, detail="Bearer token is empty")
    return token


async def get_auth_user(
    authorization: str | None = Header(default=None),
) -> AuthUser:
    """Verify a Supabase access token and return the GoTrue user. JWT only."""
    token = bearer_token(authorization)
    if token is None:
        raise HTTPException(
            status_code=401,
            detail="Sign in required. Send Authorization: Bearer <access token>.",
        )
    settings: Settings = get_settings()
    try:
        return await verify_access_token(
            token,
            base_url=settings.supabase_url,
            api_key=settings.supabase_service_role_key,
        )
    except InvalidTokenError:
        raise HTTPException(
            status_code=401, detail="Access token is invalid or expired"
        ) from None
    except AuthUnavailableError as error:
        raise HTTPException(status_code=503, detail=str(error)) from None


async def get_current_actor(
    repo: Annotated[Repository, Depends(get_repository)],
    authorization: str | None = Header(default=None),
    x_dev_profile_id: str | None = Header(default=None, alias="X-Dev-Profile-Id"),
) -> Actor:
    """Resolve the calling user, from a verified token or the development bypass.

    Role-specific lookups (vendor, rider) are attached when the profile holds that role,
    so ``/auth/me`` can answer for any role while ``get_current_vendor`` stays vendor only.
    """
    token = bearer_token(authorization)
    if token is not None:
        settings: Settings = get_settings()
        try:
            user = await verify_access_token(
                token,
                base_url=settings.supabase_url,
                api_key=settings.supabase_service_role_key,
            )
        except InvalidTokenError:
            raise HTTPException(
                status_code=401, detail="Access token is invalid or expired"
            ) from None
        except AuthUnavailableError as error:
            raise HTTPException(status_code=503, detail=str(error)) from None

        profile = await repo.get_profile(user.id)
        if profile is None:
            raise HTTPException(
                status_code=403,
                detail="This account has no Wami profile yet. Complete vendor registration.",
            )
        if not profile.get("is_active", True):
            raise HTTPException(status_code=403, detail="This account is disabled")
        return Actor(
            profile=profile,
            vendor=await _vendor_for(profile, repo),
            rider=await _rider_for(profile, repo),
            identity_source="access_token",
            user=user,
        )

    settings = get_settings()
    if not (settings.dev_auth_bypass and settings.app_env == "development"):
        raise HTTPException(
            status_code=401,
            detail=(
                "Sign in required. Send Authorization: Bearer <access token> "
                "or set DEV_AUTH_BYPASS for local development."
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
    if not profile.get("is_active", True):
        raise HTTPException(status_code=403, detail="This account is disabled")
    return Actor(
        profile=profile,
        vendor=await _vendor_for(profile, repo),
        rider=await _rider_for(profile, repo),
        identity_source="development_bypass",
    )


async def _vendor_for(profile: dict[str, Any], repo: Repository) -> dict[str, Any] | None:
    if profile.get("role") != "vendor":
        return None
    return await repo.get_vendor_by_profile(str(profile["id"]))


async def _rider_for(profile: dict[str, Any], repo: Repository) -> dict[str, Any] | None:
    if profile.get("role") != "rider":
        return None
    return await repo.get_rider_by_profile(str(profile["id"]))


async def get_current_vendor(
    actor: Annotated[Actor, Depends(get_current_actor)],
) -> VendorContext:
    """Resolve the calling vendor. This is the single seam T-005 replaced."""
    if actor.profile.get("role") != "vendor":
        raise HTTPException(
            status_code=403, detail="Vendor account required for this endpoint"
        )
    if actor.vendor is None:
        raise HTTPException(
            status_code=403,
            detail="No vendor business profile yet. Finish registration with POST /api/v1/vendors.",
        )
    return VendorContext(
        profile=actor.profile,
        vendor=actor.vendor,
        identity_source=actor.identity_source,
    )


async def get_current_rider(
    actor: Annotated[Actor, Depends(get_current_actor)],
) -> RiderContext:
    """Resolve the calling rider. A vendor account never passes this."""
    if actor.profile.get("role") != "rider":
        raise HTTPException(
            status_code=403, detail="Rider account required for this endpoint"
        )
    if actor.rider is None:
        raise HTTPException(
            status_code=403,
            detail="No rider profile yet. Register with POST /api/v1/riders.",
        )
    return RiderContext(
        profile=actor.profile,
        rider=actor.rider,
        identity_source=actor.identity_source,
    )


async def get_current_admin(
    actor: Annotated[Actor, Depends(get_current_actor)],
) -> AdminContext:
    """Authorize platform admin routes using profiles.role == 'admin'."""
    if actor.profile.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    if not actor.profile.get("is_active", True):
        raise HTTPException(status_code=403, detail="This account is disabled")
    return AdminContext(profile=actor.profile, identity_source=actor.identity_source)


async def get_verification_session(
    token: str,
    repo: Annotated[Repository, Depends(get_repository)],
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

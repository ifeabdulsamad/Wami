"""Verify Supabase Auth access tokens against the project's GoTrue endpoint.

Supabase projects sign access tokens either with the legacy shared HS256 secret or with
an asymmetric key (ES256/RS256) chosen when the project was created, and that choice can
change per project and per key rotation. Verifying both in process would mean adding a
JWT library plus JWKS fetching and key rotation handling.

Instead this asks GoTrue who the token belongs to: ``GET /auth/v1/user`` with the token as
the bearer credential. GoTrue checks the signature, the expiry and the session row, so a
token whose session was revoked by sign out stops working immediately. The response is
the user record. Only the service role key on the server can be used as the ``apikey``
header, which is fine because this module only ever runs in the API, never in the browser.

Two failure kinds are kept apart on purpose:

- ``InvalidTokenError``: GoTrue answered 401/403. The caller has no valid session.
- ``AuthUnavailableError``: GoTrue could not be asked (timeout, network, 5xx, missing
  configuration). This is a 503, not a 401: telling a signed-in user their session is
  invalid because our network is down would be a lie.

Standard library only, matching ``app/infra/supabase.py``, so no new runtime dependency.
"""

from __future__ import annotations

import asyncio
import json
import urllib.error
import urllib.request
from dataclasses import dataclass

TOKEN_TIMEOUT_SECONDS = 5.0
"""Short. A protected request should fail with 503 before the client times out."""


class TokenVerificationError(Exception):
    """Base class for token verification failures."""


class InvalidTokenError(TokenVerificationError):
    """The token is malformed, expired, revoked, or was never issued by this project."""


class AuthUnavailableError(TokenVerificationError):
    """The authentication provider could not be reached or is not configured."""


@dataclass(frozen=True)
class AuthUser:
    """The minimum GoTrue user record this application needs."""

    id: str
    email: str | None
    full_name: str | None
    role: str | None


def _verify_sync(base_url: str, api_key: str, access_token: str) -> AuthUser:
    request = urllib.request.Request(
        f"{base_url.rstrip('/')}/auth/v1/user",
        headers={
            "apikey": api_key,
            "Authorization": f"Bearer {access_token}",
            "Accept": "application/json",
        },
        method="GET",
    )
    try:
        with urllib.request.urlopen(request, timeout=TOKEN_TIMEOUT_SECONDS) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        if error.code in (401, 403):
            raise InvalidTokenError("Access token is invalid or expired") from None
        raise AuthUnavailableError(f"Authentication provider answered HTTP {error.code}") from None
    except (urllib.error.URLError, OSError, ValueError, TimeoutError):
        raise AuthUnavailableError("Authentication provider is unreachable") from None

    user_id = payload.get("id") if isinstance(payload, dict) else None
    if not user_id:
        raise AuthUnavailableError("Authentication provider returned an unexpected body")

    metadata = payload.get("user_metadata") or {}
    full_name = metadata.get("full_name") if isinstance(metadata, dict) else None
    return AuthUser(
        id=str(user_id),
        email=payload.get("email"),
        full_name=full_name if isinstance(full_name, str) and full_name.strip() else None,
        role=payload.get("role"),
    )


async def verify_access_token(
    access_token: str,
    *,
    base_url: str | None,
    api_key: str | None,
) -> AuthUser:
    """Ask GoTrue who this token belongs to. Never echoes the token in an error."""
    if not access_token or not access_token.strip():
        raise InvalidTokenError("Access token is empty")
    if not base_url or not api_key:
        raise AuthUnavailableError("Supabase authentication is not configured on the server")
    return await asyncio.to_thread(_verify_sync, base_url, api_key, access_token)

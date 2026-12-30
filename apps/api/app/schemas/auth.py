"""Schemas for the authenticated identity and vendor onboarding.

``GET /api/v1/auth/me`` returns the profile fields flat, matching the example in
``API specification and integration.md`` section 5, with the vendor or rider row
attached alongside. ``identity_source`` says how the caller was identified, so a
development bypass is never mistaken for a verified login.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, field_validator

LanguageCode = Literal["en", "yo", "pcm", "ha"]


class VendorPublic(BaseModel):
    """The vendor business row as returned to its owner."""

    id: str
    business_name: str
    business_phone: str | None = None
    business_email: str | None = None
    business_address: str | None = None
    default_language: str
    is_active: bool = True


class RiderPublic(BaseModel):
    """The rider row as returned to its owner."""

    id: str
    vehicle_type: str | None = None
    availability_status: str
    is_active: bool = True


class AuthMe(BaseModel):
    """The calling profile with its role-specific row."""

    id: str
    full_name: str
    email: str | None = None
    role: str
    preferred_language: str
    is_active: bool = True
    identity_source: Literal["access_token", "development_bypass"]
    vendor: VendorPublic | None = None
    rider: RiderPublic | None = None


class VendorCreateRequest(BaseModel):
    """Business details for a newly signed up vendor.

    The spec body is ``business_name``, ``business_phone`` and ``business_address``.
    ``business_email``, ``default_language`` and ``full_name`` are additive: a phone sign
    up may have no email, and ``full_name`` is only used when the account has no profile
    row yet and the auth user carries no full name in its metadata.
    """

    business_name: str = Field(min_length=1, max_length=160)
    business_phone: str | None = Field(default=None, max_length=40)
    business_email: str | None = Field(default=None, max_length=200)
    business_address: str | None = Field(default=None, max_length=300)
    default_language: LanguageCode = "en"
    full_name: str | None = Field(default=None, max_length=160)

    @field_validator("business_name")
    @classmethod
    def _business_name_not_blank(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("business_name cannot be blank")
        return cleaned

    @field_validator("business_phone", "business_email", "business_address", "full_name")
    @classmethod
    def _blank_becomes_none(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class ProfilePublic(BaseModel):
    """Editable profile fields returned from PATCH /api/v1/profiles/me."""

    id: str
    full_name: str
    email: str | None = None
    phone_number: str | None = None
    role: str
    preferred_language: str
    is_active: bool = True


class ProfileUpdateRequest(BaseModel):
    """Allowed self-service profile updates (never role or is_active)."""

    full_name: str | None = Field(default=None, min_length=1, max_length=160)
    phone_number: str | None = Field(default=None, max_length=40)
    preferred_language: LanguageCode | None = None

    @field_validator("full_name")
    @classmethod
    def _full_name_not_blank(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("full_name cannot be blank")
        return cleaned

    @field_validator("phone_number")
    @classmethod
    def _phone_blank_becomes_none(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class VendorUpdateRequest(BaseModel):
    """Allowed vendor business profile updates."""

    business_name: str | None = Field(default=None, min_length=1, max_length=160)
    business_phone: str | None = Field(default=None, max_length=40)
    business_email: str | None = Field(default=None, max_length=200)
    business_address: str | None = Field(default=None, max_length=300)
    default_language: LanguageCode | None = None

    @field_validator("business_name")
    @classmethod
    def _vendor_name_not_blank(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("business_name cannot be blank")
        return cleaned

    @field_validator("business_phone", "business_email", "business_address")
    @classmethod
    def _optional_blank_becomes_none(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None

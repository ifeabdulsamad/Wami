"""Customer schemas for vendor-scoped customer management."""

from __future__ import annotations

from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field, field_validator

SupportedLanguage = Literal["en", "yo", "pcm", "ha"]


class CustomerCreateRequest(BaseModel):
    full_name: str = Field(min_length=1, max_length=200)
    phone_number: str | None = Field(default=None, max_length=32)
    preferred_language: SupportedLanguage = "en"

    @field_validator("full_name")
    @classmethod
    def _name_not_blank(cls, value: str) -> str:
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


class CustomerUpdateRequest(BaseModel):
    full_name: str | None = Field(default=None, min_length=1, max_length=200)
    phone_number: str | None = Field(default=None, max_length=32)
    preferred_language: SupportedLanguage | None = None

    @field_validator("full_name")
    @classmethod
    def _name_not_blank(cls, value: str | None) -> str | None:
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


class CustomerPublic(BaseModel):
    id: UUID
    vendor_id: UUID
    full_name: str
    phone_number: str | None = None
    preferred_language: str
    created_at: str


class CustomerList(BaseModel):
    items: list[CustomerPublic]
    limit: int
    offset: int

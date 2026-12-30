"""Delivery request and response schemas.

Shapes follow Docs/SPECIFICATION_RECONCILIATION.md sections 4 and 5. The two rules that
show up in the types: the customer's original_description is required and never
rewritten, and latitude/longitude are absent until a customer confirms.
"""

from __future__ import annotations

from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field, field_validator

SupportedLanguage = Literal["en", "yo", "pcm", "ha"]


class CustomerIn(BaseModel):
    """The customer a delivery is for. Created inline, scoped to the vendor."""

    full_name: str = Field(min_length=1, max_length=200)
    phone_number: str | None = Field(default=None, max_length=32)
    preferred_language: SupportedLanguage = "en"


class AddressIn(BaseModel):
    """What the customer said. Stored verbatim; never cleaned up or rewritten."""

    original_description: str = Field(min_length=1, max_length=1000)


class DeliveryCreateRequest(BaseModel):
    """Body of POST /api/v1/deliveries."""

    customer: CustomerIn
    address: AddressIn
    order_reference: str | None = Field(default=None, max_length=100)
    delivery_notes: str | None = Field(default=None, max_length=1000)


class DeliveryList(BaseModel):
    """One page of a vendor's deliveries."""

    items: list[DeliverySummary]
    limit: int
    offset: int


class DeliverySummary(BaseModel):
    """What the vendor sees for one delivery."""

    id: UUID
    reference: str
    status: str
    order_reference: str | None
    delivery_notes: str | None
    created_at: str
    customer: dict[str, object]
    address: dict[str, object]


class DeliveryUpdateRequest(BaseModel):
    """Body of PATCH /api/v1/deliveries/{delivery_id}."""

    order_reference: str | None = Field(default=None, max_length=100)
    delivery_notes: str | None = Field(default=None, max_length=1000)

    @field_validator("order_reference", "delivery_notes")
    @classmethod
    def _blank_becomes_none(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class DeliveryCancelRequest(BaseModel):
    """Optional cancellation reason for POST /api/v1/deliveries/{delivery_id}/cancel."""

    reason: str | None = Field(default=None, max_length=500)

    @field_validator("reason")
    @classmethod
    def _reason_blank_becomes_none(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None

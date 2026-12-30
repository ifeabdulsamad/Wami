"""Verification session and customer-facing schemas.

The customer flow never exposes internal notes, phone numbers or other deliveries. The
public context carries the delivery reference, the vendor name, the customer's first
name, what the customer originally said, and the candidates waiting for a decision.
"""

from __future__ import annotations

from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field


class SessionCreated(BaseModel):
    """Response for POST /api/v1/deliveries/{id}/verification-sessions.

    ``verify_url`` contains the raw token and is returned exactly once.
    """

    session_id: UUID
    session_status: str
    expires_at: str
    verify_url: str


class CandidateView(BaseModel):
    """One candidate destination the customer can accept or reject."""

    id: UUID
    provider: str
    formatted_address: str | None
    area_name: str | None
    latitude: float | None
    longitude: float | None
    source_type: str
    match_score: float | None
    selected_by_customer: bool


class PublicSessionView(BaseModel):
    reference: str
    vendor_name: str
    customer_first_name: str
    session_status: str
    language: str
    expires_at: str
    original_description: str
    verification_status: str
    confirmed: bool
    confirmed_latitude: float | None
    confirmed_longitude: float | None
    candidates: list[CandidateView]


class GpsSubmission(BaseModel):
    """Consented browser GPS. Coordinates are the customer's own, not a geocoder guess."""

    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    accuracy_meters: float | None = Field(default=None, ge=0, le=100000)


class SearchResult(BaseModel):
    """Outcome of a map search on the customer's own description."""

    provider: str
    session_status: str
    verification_status: str
    candidates: list[CandidateView]
    message: str
    geocoder_candidates_found: int


class GpsAccepted(BaseModel):
    candidate_id: UUID
    session_status: str
    message: str


class ConfirmRequest(BaseModel):
    """Explicit confirmation of one candidate. ``confirmation`` must be literal true."""

    candidate_id: UUID
    confirmation: Literal[True]


class ConfirmationResult(BaseModel):
    reference: str
    address_id: UUID
    verification_status: str
    delivery_status: str
    latitude: float
    longitude: float
    confirmed_candidate_id: UUID


class VerificationHistoryItem(BaseModel):
    """One verification session attempt as shown in Verification History."""

    id: UUID
    delivery_id: UUID
    delivery_reference: str
    customer_name: str
    original_description: str
    verification_status: str
    session_status: str
    verification_method: str
    token_prefix: str
    customer_confirmed: bool
    confirmed_by_channel: str | None = None
    confirmed_at: str | None = None
    expires_at: str
    revoked_at: str | None = None
    created_at: str


class VerificationHistoryList(BaseModel):
    items: list[VerificationHistoryItem]
    limit: int
    offset: int


class EscalateResult(BaseModel):
    session_id: UUID
    session_status: str
    verification_status: str

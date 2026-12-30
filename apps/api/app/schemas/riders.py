"""Rider request and response schemas (T-015).

Two rules show up in the types: a rider never sends a coordinate or a confirmation (the
verified destination is read only, and only the internal fields the rider needs to find
the door are filled), and the original description is returned next to the confirmed
destination as its own field, so the screen can draw the unverified text separately.
"""

from __future__ import annotations

from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field

RiderAvailabilityTarget = Literal["available", "offline"]
RiderStatusTarget = Literal[
    "picked_up",
    "in_transit",
    "arrived",
    "delivered",
    "delivery_failed",
]


class RiderRegistrationRequest(BaseModel):
    """Body of POST /api/v1/riders. The profile is created from the verified token."""

    full_name: str | None = Field(default=None, max_length=200)
    phone_number: str | None = Field(default=None, max_length=32)
    vehicle_type: str | None = Field(default=None, max_length=100)
    vehicle_registration: str | None = Field(default=None, max_length=50)


class RiderAvailabilityRequest(BaseModel):
    """Body of PATCH /api/v1/riders/me."""

    availability_status: RiderAvailabilityTarget


class RiderStatusRequest(BaseModel):
    """Body of POST /api/v1/riders/me/deliveries/{id}/status."""

    status: RiderStatusTarget


class RiderIssueRequest(BaseModel):
    """Body of POST /api/v1/riders/me/deliveries/{id}/report-issue."""

    note: str = Field(min_length=1, max_length=1000)


class RiderPublic(BaseModel):
    """A rider as the vendor list and the rider's own screen see them."""

    id: UUID
    profile_id: UUID
    full_name: str | None
    phone_number: str | None
    vehicle_type: str | None
    vehicle_registration: str | None
    availability_status: str
    is_active: bool
    created_at: str


class RiderList(BaseModel):
    items: list[RiderPublic]
    limit: int
    offset: int


class ConfirmedDestination(BaseModel):
    """What the customer confirmed. Present only when verification_status is confirmed."""

    formatted_address: str | None
    neighbourhood: str | None
    latitude: float | None
    longitude: float | None
    precision_type: str
    landmarks: list[str] = []


class RiderDelivery(BaseModel):
    """One delivery assigned to the calling rider."""

    id: UUID
    reference: str
    status: str
    order_reference: str | None
    delivery_notes: str | None
    assignment_id: UUID
    assigned_at: str
    assignment_notes: str | None
    customer: dict[str, object]
    confirmed_destination: ConfirmedDestination | None
    original_description: str


class RiderDeliveryList(BaseModel):
    items: list[RiderDelivery]
    limit: int
    offset: int


class AssignRiderRequest(BaseModel):
    """Body of POST /api/v1/deliveries/{id}/assign-rider."""

    rider_id: UUID
    notes: str | None = Field(default=None, max_length=500)
    override_reason: str | None = Field(default=None, max_length=500)


class AssignmentView(BaseModel):
    """One row of rider_assignments, as the vendor history sees it."""

    id: UUID
    delivery_id: UUID
    rider_id: UUID
    rider_name: str | None
    status: str
    notes: str | None
    assigned_at: str
    ended_at: str | None


class AssignmentList(BaseModel):
    items: list[AssignmentView]


class IssueReported(BaseModel):
    """What report-issue returns."""

    delivery_id: UUID
    note: str
    reported_at: str

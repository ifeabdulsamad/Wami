"""Admin schemas."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from pydantic import BaseModel


class AdminVendorItem(BaseModel):
    id: UUID
    profile_id: UUID
    business_name: str
    business_phone: str | None = None
    business_email: str | None = None
    default_language: str
    is_active: bool
    owner_name: str | None = None
    created_at: str


class AdminVendorList(BaseModel):
    items: list[AdminVendorItem]
    limit: int
    offset: int


class VendorStatusUpdateRequest(BaseModel):
    is_active: bool


class AuditLogItem(BaseModel):
    id: UUID
    actor_id: UUID | None = None
    actor_role: str | None = None
    action: str
    entity_type: str
    entity_id: UUID | None = None
    metadata: dict[str, Any] = {}
    created_at: str


class AuditLogList(BaseModel):
    items: list[AuditLogItem]
    limit: int
    offset: int


class FailedCallItem(BaseModel):
    id: UUID
    verification_session_id: UUID | None = None
    provider: str | None = None
    call_status: str
    failure_reason: str | None = None
    duration_seconds: int | None = None
    created_at: str


class FailedCallList(BaseModel):
    items: list[FailedCallItem]
    limit: int
    offset: int


class AdminOverview(BaseModel):
    total_vendors: int
    active_vendors: int
    total_riders: int
    available_riders: int
    total_deliveries: int
    confirmed_deliveries: int
    recent_audit_logs: list[AuditLogItem]

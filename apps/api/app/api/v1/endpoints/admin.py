"""Admin endpoints for platform oversight and audit logs."""

from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Query

from app.api.deps import AdminContext, get_current_admin, get_repository
from app.api.v1.endpoints.riders import _public as rider_public
from app.domain.audit import build_audit_event
from app.infra.repository import Repository
from app.schemas.admin import (
    AdminOverview,
    AdminVendorItem,
    AdminVendorList,
    AuditLogItem,
    AuditLogList,
    FailedCallItem,
    FailedCallList,
    VendorStatusUpdateRequest,
)
from app.schemas.common import ApiSuccess
from app.schemas.riders import RiderList

router = APIRouter(prefix="/admin", tags=["admin"])


def _vendor_item(row: dict[str, Any]) -> AdminVendorItem:
    profile = row.get("profiles") or {}
    return AdminVendorItem(
        id=row["id"],
        profile_id=row["profile_id"],
        business_name=str(row.get("business_name") or ""),
        business_phone=row.get("business_phone"),
        business_email=row.get("business_email"),
        default_language=str(row.get("default_language") or "en"),
        is_active=bool(row.get("is_active", True)),
        owner_name=profile.get("full_name"),
        created_at=str(row["created_at"]),
    )


def _audit_item(row: dict[str, Any]) -> AuditLogItem:
    return AuditLogItem(
        id=row["id"],
        actor_id=row.get("actor_id"),
        actor_role=row.get("actor_role"),
        action=str(row.get("action") or ""),
        entity_type=str(row.get("entity_type") or ""),
        entity_id=row.get("entity_id"),
        metadata=row.get("metadata") or {},
        created_at=str(row["created_at"]),
    )


@router.get("/overview", response_model=ApiSuccess[AdminOverview])
async def overview(
    admin: Annotated[AdminContext, Depends(get_current_admin)],
    repo: Annotated[Repository, Depends(get_repository)],
) -> ApiSuccess[AdminOverview]:
    """Platform-wide KPIs and recent audit activity."""
    vendors = await repo.list_all_vendors(limit=100)
    riders = await repo.list_riders(limit=100)
    deliveries = await repo.list_all_deliveries(limit=100)
    audit_rows = await repo.list_audit_logs(limit=10)

    confirmed = sum(
        1
        for d in deliveries
        if (d.get("addresses") or {}).get("verification_status") == "confirmed"
    )
    available_riders = sum(1 for r in riders if r.get("availability_status") == "available")

    return ApiSuccess(
        message="Admin overview",
        data=AdminOverview(
            total_vendors=len(vendors),
            active_vendors=sum(1 for v in vendors if v.get("is_active", True)),
            total_riders=len(riders),
            available_riders=available_riders,
            total_deliveries=len(deliveries),
            confirmed_deliveries=confirmed,
            recent_audit_logs=[_audit_item(row) for row in audit_rows],
        ),
        meta={"admin_id": admin.profile_id},
    )


@router.get("/vendors", response_model=ApiSuccess[AdminVendorList])
async def list_vendors(
    admin: Annotated[AdminContext, Depends(get_current_admin)],
    repo: Annotated[Repository, Depends(get_repository)],
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> ApiSuccess[AdminVendorList]:
    rows = await repo.list_all_vendors(limit=limit, offset=offset)
    items = [_vendor_item(row) for row in rows]
    return ApiSuccess(
        message="Vendors",
        data=AdminVendorList(items=items, limit=limit, offset=offset),
        meta={"count": len(items)},
    )


@router.patch("/vendors/{vendor_id}/status", response_model=ApiSuccess[AdminVendorItem])
async def update_vendor_status(
    vendor_id: str,
    payload: VendorStatusUpdateRequest,
    admin: Annotated[AdminContext, Depends(get_current_admin)],
    repo: Annotated[Repository, Depends(get_repository)],
) -> ApiSuccess[AdminVendorItem]:
    existing = await repo.get_vendor(vendor_id)
    if existing is None:
        raise HTTPException(status_code=404, detail="Vendor not found")

    updated_rows = await repo.update_vendor(vendor_id, {"is_active": payload.is_active})
    updated = updated_rows[0] if updated_rows else {**existing, "is_active": payload.is_active}

    await repo.append_audit(
        build_audit_event(
            action="vendor.status_changed",
            entity_type="vendors",
            entity_id=vendor_id,
            actor_role="admin",
            actor_id=admin.profile_id,
            metadata={"is_active": payload.is_active},
        )
    )
    return ApiSuccess(message="Vendor status updated", data=_vendor_item(updated))


@router.get("/riders", response_model=ApiSuccess[RiderList])
async def list_riders(
    admin: Annotated[AdminContext, Depends(get_current_admin)],
    repo: Annotated[Repository, Depends(get_repository)],
    availability: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> ApiSuccess[RiderList]:
    rows = await repo.list_riders(availability=availability, limit=limit, offset=offset)
    return ApiSuccess(
        message="Riders",
        data=RiderList(items=[rider_public(row) for row in rows], limit=limit, offset=offset),
        meta={"count": len(rows)},
    )


@router.get("/failed-calls", response_model=ApiSuccess[FailedCallList])
async def list_failed_calls(
    admin: Annotated[AdminContext, Depends(get_current_admin)],
    repo: Annotated[Repository, Depends(get_repository)],
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> ApiSuccess[FailedCallList]:
    rows = await repo.list_failed_calls(limit=limit, offset=offset)
    items = [
        FailedCallItem(
            id=row["id"],
            verification_session_id=row.get("verification_session_id"),
            provider=row.get("provider"),
            call_status=str(row.get("call_status") or "failed"),
            failure_reason=row.get("failure_reason"),
            duration_seconds=row.get("duration_seconds"),
            created_at=str(row["created_at"]),
        )
        for row in rows
    ]
    return ApiSuccess(
        message="Failed calls",
        data=FailedCallList(items=items, limit=limit, offset=offset),
        meta={"count": len(items)},
    )


@router.get("/audit-logs", response_model=ApiSuccess[AuditLogList])
async def list_audit_logs(
    admin: Annotated[AdminContext, Depends(get_current_admin)],
    repo: Annotated[Repository, Depends(get_repository)],
    action: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> ApiSuccess[AuditLogList]:
    rows = await repo.list_audit_logs(action=action, limit=limit, offset=offset)
    items = [_audit_item(row) for row in rows]
    return ApiSuccess(
        message="Audit logs",
        data=AuditLogList(items=items, limit=limit, offset=offset),
        meta={"count": len(items)},
    )

"""Delivery endpoints.

POST /api/v1/deliveries creates the customer, the address and the delivery in one call,
which is what the spec describes for delivery creation. There is no transaction around
those three inserts yet, because PostgREST has none; a failure part way through can leave
a customer or address with no delivery. Known limitation, recorded in state.md, fixed by
moving the bundle into a Postgres function.

GET /api/v1/deliveries/{id} is vendor scoped: another vendor's delivery is a 404, not a
403, so the endpoint does not confirm that an id exists.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Query

from app.api.deps import VendorContext, get_current_vendor, get_repository
from app.api.v1.endpoints.riders import assignment_view
from app.domain.audit import build_audit_event
from app.domain.rider import assignment_override, require_rider_assignable
from app.domain.verification import (
    DeliveryStatus,
    are_coords_expired,
    transition_delivery_status,
)
from app.infra.repository import Repository
from app.schemas.common import ApiSuccess
from app.schemas.deliveries import (
    DeliveryCancelRequest,
    DeliveryCreateRequest,
    DeliveryList,
    DeliverySummary,
    DeliveryUpdateRequest,
)
from app.schemas.riders import (
    AssignmentList,
    AssignmentView,
    AssignRiderRequest,
)

router = APIRouter(prefix="/deliveries", tags=["deliveries"])


def _summary(delivery: dict[str, Any]) -> DeliverySummary:
    customer = delivery.get("customers") or {}
    address = delivery.get("addresses") or {}
    expired = are_coords_expired(address)
    return DeliverySummary(
        id=delivery["id"],
        reference=delivery["reference"],
        status=delivery["status"],
        order_reference=delivery.get("order_reference"),
        delivery_notes=delivery.get("delivery_notes"),
        created_at=str(delivery["created_at"]),
        customer={
            "id": customer.get("id"),
            "full_name": customer.get("full_name"),
            "preferred_language": customer.get("preferred_language"),
        },
        address={
            "id": address.get("id"),
            "original_description": address.get("original_description"),
            "verification_status": (
                "needs_review" if expired else address.get("verification_status")
            ),
            "latitude": None if expired else address.get("latitude"),
            "longitude": None if expired else address.get("longitude"),
        },
    )


@router.post("", status_code=201, response_model=ApiSuccess[DeliverySummary])
async def create_delivery(
    payload: DeliveryCreateRequest,
    vendor: Annotated[VendorContext, Depends(get_current_vendor)],
    repo: Annotated[Repository, Depends(get_repository)],
) -> ApiSuccess[DeliverySummary]:
    """Create a delivery with its customer and initial address."""
    customer = await repo.create_customer(
        vendor_id=vendor.vendor_id,
        full_name=payload.customer.full_name,
        phone_number=payload.customer.phone_number,
        preferred_language=payload.customer.preferred_language,
    )
    address = await repo.create_address(
        customer_id=str(customer["id"]),
        original_description=payload.address.original_description,
    )
    delivery = await repo.create_delivery(
        vendor_id=vendor.vendor_id,
        customer_id=str(customer["id"]),
        address_id=str(address["id"]),
        order_reference=payload.order_reference,
        delivery_notes=payload.delivery_notes,
    )

    await repo.append_audit(
        build_audit_event(
            action="delivery.created",
            entity_type="deliveries",
            entity_id=str(delivery["id"]),
            actor_role="vendor",
            actor_id=vendor.profile_id,
            metadata={"status": delivery["status"]},
        )
    )

    full = await repo.get_delivery(str(delivery["id"]))
    return ApiSuccess(message="Delivery created", data=_summary(full or delivery))


@router.get("", response_model=ApiSuccess[DeliveryList])
async def list_deliveries(
    vendor: Annotated[VendorContext, Depends(get_current_vendor)],
    repo: Annotated[Repository, Depends(get_repository)],
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    status: str | None = Query(default=None),
) -> ApiSuccess[DeliveryList]:
    """List this vendor's deliveries, newest first."""
    rows = await repo.list_deliveries(
        vendor_id=vendor.vendor_id, limit=limit, offset=offset, status=status
    )
    return ApiSuccess(
        message="Deliveries",
        data=DeliveryList(
            items=[_summary(row) for row in rows],
            limit=limit,
            offset=offset,
        ),
        meta={"count": len(rows), "limit": limit, "offset": offset},
    )


@router.get("/{delivery_id}", response_model=ApiSuccess[DeliverySummary])
async def get_delivery(
    delivery_id: str,
    vendor: Annotated[VendorContext, Depends(get_current_vendor)],
    repo: Annotated[Repository, Depends(get_repository)],
) -> ApiSuccess[DeliverySummary]:
    """Return one delivery belonging to the calling vendor."""
    delivery = await repo.get_delivery(delivery_id)
    if delivery is None or str(delivery["vendor_id"]) != vendor.vendor_id:
        raise HTTPException(status_code=404, detail="Delivery not found")
    return ApiSuccess(message="Delivery found", data=_summary(delivery))


@router.post(
    "/{delivery_id}/assign-rider",
    status_code=201,
    response_model=ApiSuccess[AssignmentView],
)
async def assign_rider(
    delivery_id: str,
    payload: AssignRiderRequest,
    vendor: Annotated[VendorContext, Depends(get_current_vendor)],
    repo: Annotated[Repository, Depends(get_repository)],
) -> ApiSuccess[AssignmentView]:
    """Give a delivery to a rider. Reassignment is the same call.

    The delivery must belong to the calling vendor. The rider must be active and
    available. An address the customer has not confirmed can still be assigned, but only
    with an ``override_reason`` (ADR-008 D-5) and the override is written to the audit
    log. An existing active assignment is closed as ``reassigned`` before the new one is
    created, because the database allows only one active assignment per delivery.
    """
    delivery = await repo.get_delivery(delivery_id)
    if delivery is None or str(delivery["vendor_id"]) != vendor.vendor_id:
        raise HTTPException(status_code=404, detail="Delivery not found")

    rider = await repo.get_rider(str(payload.rider_id))
    if rider is None:
        raise HTTPException(status_code=404, detail="Rider not found")

    require_rider_assignable(rider)

    address = delivery.get("addresses") or {}
    override = assignment_override(
        str(delivery["status"]),
        address.get("verification_status") == "confirmed",
        payload.override_reason,
    )

    now = datetime.now(UTC)
    previous = await repo.get_active_assignment(delivery_id)
    if previous is not None:
        await repo.update_assignment(
            str(previous["id"]), {"status": "reassigned", "ended_at": now.isoformat()}
        )
        if str(previous["rider_id"]) != str(payload.rider_id):
            # The rider who lost the delivery is free again; the new rider is set busy below.
            await repo.update_rider(
                str(previous["rider_id"]), {"availability_status": "available"}
            )

    assignment = await repo.create_assignment(
        delivery_id=delivery_id,
        rider_id=str(payload.rider_id),
        assigned_by_profile_id=vendor.profile_id,
        notes=payload.notes,
    )
    await repo.update_delivery(
        delivery_id, {"status": "assigned", "rider_id": str(payload.rider_id)}
    )
    await repo.update_rider(str(payload.rider_id), {"availability_status": "busy"})

    await repo.append_audit(
        build_audit_event(
            action="delivery.rider_assigned",
            entity_type="deliveries",
            entity_id=delivery_id,
            actor_role="vendor",
            actor_id=vendor.profile_id,
            metadata={
                "rider_id": str(payload.rider_id),
                "assignment_id": str(assignment["id"]),
                "override": override,
                "override_reason": (payload.override_reason or "").strip() if override else None,
                "replaced_assignment_id": str(previous["id"]) if previous else None,
            },
        )
    )

    view = assignment_view({**assignment, "riders": rider})
    if hasattr(repo, "create_notification") and rider.get("profile_id"):
        await repo.create_notification(
            profile_id=str(rider["profile_id"]),
            delivery_id=delivery_id,
            title="New delivery assigned",
            message=f"{delivery['reference']} has been assigned to you.",
            notification_type="rider_assigned",
        )
    return ApiSuccess(message="Rider assigned", data=view)


@router.get("/{delivery_id}/rider-assignments", response_model=ApiSuccess[AssignmentList])
async def list_rider_assignments(
    delivery_id: str,
    vendor: Annotated[VendorContext, Depends(get_current_vendor)],
    repo: Annotated[Repository, Depends(get_repository)],
) -> ApiSuccess[AssignmentList]:
    """Every assignment this delivery has had, newest first."""
    delivery = await repo.get_delivery(delivery_id)
    if delivery is None or str(delivery["vendor_id"]) != vendor.vendor_id:
        raise HTTPException(status_code=404, detail="Delivery not found")

    rows = await repo.list_assignments(delivery_id)
    return ApiSuccess(
        message="Rider assignments",
        data=AssignmentList(items=[assignment_view(row) for row in rows]),
        meta={"count": len(rows)},
    )


@router.patch("/{delivery_id}", response_model=ApiSuccess[DeliverySummary])
async def update_delivery(
    delivery_id: str,
    payload: DeliveryUpdateRequest,
    vendor: Annotated[VendorContext, Depends(get_current_vendor)],
    repo: Annotated[Repository, Depends(get_repository)],
) -> ApiSuccess[DeliverySummary]:
    """Update order_reference or delivery_notes on a non-terminal delivery."""
    delivery = await repo.get_delivery(delivery_id)
    if delivery is None or str(delivery["vendor_id"]) != vendor.vendor_id:
        raise HTTPException(status_code=404, detail="Delivery not found")

    if str(delivery["status"]) in ("delivered", "delivery_failed", "cancelled"):
        raise HTTPException(
            status_code=409,
            detail=f"Cannot edit a delivery in status '{delivery['status']}'",
        )

    patch = payload.model_dump(exclude_unset=True)
    if not patch:
        raise HTTPException(status_code=400, detail="No delivery fields provided to update")

    await repo.update_delivery(delivery_id, patch)
    await repo.append_audit(
        build_audit_event(
            action="delivery.updated",
            entity_type="deliveries",
            entity_id=delivery_id,
            actor_role="vendor",
            actor_id=vendor.profile_id,
            metadata={"fields": sorted(patch.keys())},
        )
    )

    updated = await repo.get_delivery(delivery_id)
    return ApiSuccess(message="Delivery updated", data=_summary(updated or {**delivery, **patch}))


@router.post("/{delivery_id}/cancel", response_model=ApiSuccess[DeliverySummary])
async def cancel_delivery(
    delivery_id: str,
    vendor: Annotated[VendorContext, Depends(get_current_vendor)],
    repo: Annotated[Repository, Depends(get_repository)],
    payload: DeliveryCancelRequest | None = None,
) -> ApiSuccess[DeliverySummary]:
    """Cancel an eligible delivery, freeing any actively assigned rider."""
    delivery = await repo.get_delivery(delivery_id)
    if delivery is None or str(delivery["vendor_id"]) != vendor.vendor_id:
        raise HTTPException(status_code=404, detail="Delivery not found")

    current = DeliveryStatus(str(delivery["status"]))
    address = delivery.get("addresses") or {}
    transition_delivery_status(
        current,
        DeliveryStatus.CANCELLED,
        verified_address=address.get("verification_status") == "confirmed",
    )

    now = datetime.now(UTC).isoformat()
    active_assignment = await repo.get_active_assignment(delivery_id)
    if active_assignment is not None:
        await repo.update_assignment(
            str(active_assignment["id"]),
            {"status": "unassigned", "ended_at": now},
        )
        await repo.update_rider(
            str(active_assignment["rider_id"]),
            {"availability_status": "available"},
        )

    await repo.update_delivery(delivery_id, {"status": "cancelled", "rider_id": None})
    await repo.append_audit(
        build_audit_event(
            action="delivery.cancelled",
            entity_type="deliveries",
            entity_id=delivery_id,
            actor_role="vendor",
            actor_id=vendor.profile_id,
            metadata={"from": str(current), "reason": payload.reason if payload else None},
        )
    )

    updated = await repo.get_delivery(delivery_id)
    return ApiSuccess(
        message="Delivery cancelled",
        data=_summary(updated or {**delivery, "status": "cancelled"}),
    )

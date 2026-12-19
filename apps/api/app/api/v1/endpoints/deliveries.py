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

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query

from app.api.deps import VendorContext, get_current_vendor, get_repository
from app.domain.audit import build_audit_event
from app.infra.repository import Repository
from app.schemas.common import ApiSuccess
from app.schemas.deliveries import DeliveryCreateRequest, DeliveryList, DeliverySummary

router = APIRouter(prefix="/deliveries", tags=["deliveries"])


def _summary(delivery: dict[str, Any]) -> DeliverySummary:
    customer = delivery.get("customers") or {}
    address = delivery.get("addresses") or {}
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
            "verification_status": address.get("verification_status"),
            "latitude": address.get("latitude"),
            "longitude": address.get("longitude"),
        },
    )


@router.post("", status_code=201, response_model=ApiSuccess[DeliverySummary])
async def create_delivery(
    payload: DeliveryCreateRequest,
    vendor: VendorContext = Depends(get_current_vendor),
    repo: Repository = Depends(get_repository),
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
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    status: str | None = Query(default=None),
    vendor: VendorContext = Depends(get_current_vendor),
    repo: Repository = Depends(get_repository),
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
    vendor: VendorContext = Depends(get_current_vendor),
    repo: Repository = Depends(get_repository),
) -> ApiSuccess[DeliverySummary]:
    """Return one delivery belonging to the calling vendor."""
    delivery = await repo.get_delivery(delivery_id)
    if delivery is None or str(delivery["vendor_id"]) != vendor.vendor_id:
        raise HTTPException(status_code=404, detail="Delivery not found")
    return ApiSuccess(message="Delivery found", data=_summary(delivery))

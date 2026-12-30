"""Vendor-scoped customer CRUD endpoints."""

from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Query

from app.api.deps import VendorContext, get_current_vendor, get_repository
from app.domain.audit import build_audit_event
from app.infra.repository import Repository
from app.schemas.common import ApiSuccess
from app.schemas.customers import (
    CustomerCreateRequest,
    CustomerList,
    CustomerPublic,
    CustomerUpdateRequest,
)

router = APIRouter(prefix="/customers", tags=["customers"])


def _public(row: dict[str, Any]) -> CustomerPublic:
    return CustomerPublic(
        id=row["id"],
        vendor_id=row["vendor_id"],
        full_name=str(row.get("full_name") or ""),
        phone_number=row.get("phone_number"),
        preferred_language=str(row.get("preferred_language") or "en"),
        created_at=str(row["created_at"]),
    )


@router.post("", status_code=201, response_model=ApiSuccess[CustomerPublic])
async def create_customer(
    payload: CustomerCreateRequest,
    vendor: Annotated[VendorContext, Depends(get_current_vendor)],
    repo: Annotated[Repository, Depends(get_repository)],
) -> ApiSuccess[CustomerPublic]:
    row = await repo.create_customer(
        vendor_id=vendor.vendor_id,
        full_name=payload.full_name,
        phone_number=payload.phone_number,
        preferred_language=payload.preferred_language,
    )
    await repo.append_audit(
        build_audit_event(
            action="customer.created",
            entity_type="customers",
            entity_id=str(row["id"]),
            actor_role="vendor",
            actor_id=vendor.profile_id,
        )
    )
    return ApiSuccess(message="Customer created", data=_public(row))


@router.get("", response_model=ApiSuccess[CustomerList])
async def list_customers(
    vendor: Annotated[VendorContext, Depends(get_current_vendor)],
    repo: Annotated[Repository, Depends(get_repository)],
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> ApiSuccess[CustomerList]:
    rows = await repo.list_customers(vendor.vendor_id, limit=limit, offset=offset)
    items = [_public(row) for row in rows]
    return ApiSuccess(
        message="Customers",
        data=CustomerList(items=items, limit=limit, offset=offset),
        meta={"count": len(items), "limit": limit, "offset": offset},
    )


@router.get("/{customer_id}", response_model=ApiSuccess[CustomerPublic])
async def get_customer(
    customer_id: str,
    vendor: Annotated[VendorContext, Depends(get_current_vendor)],
    repo: Annotated[Repository, Depends(get_repository)],
) -> ApiSuccess[CustomerPublic]:
    row = await repo.get_customer(customer_id)
    if row is None or str(row["vendor_id"]) != vendor.vendor_id:
        raise HTTPException(status_code=404, detail="Customer not found")
    return ApiSuccess(message="Customer found", data=_public(row))


@router.patch("/{customer_id}", response_model=ApiSuccess[CustomerPublic])
async def update_customer(
    customer_id: str,
    payload: CustomerUpdateRequest,
    vendor: Annotated[VendorContext, Depends(get_current_vendor)],
    repo: Annotated[Repository, Depends(get_repository)],
) -> ApiSuccess[CustomerPublic]:
    row = await repo.get_customer(customer_id)
    if row is None or str(row["vendor_id"]) != vendor.vendor_id:
        raise HTTPException(status_code=404, detail="Customer not found")

    patch = payload.model_dump(exclude_unset=True)
    if not patch:
        raise HTTPException(status_code=400, detail="No customer fields provided to update")

    updated_rows = await repo.update_customer(customer_id, patch)
    updated = updated_rows[0] if updated_rows else {**row, **patch}

    await repo.append_audit(
        build_audit_event(
            action="customer.updated",
            entity_type="customers",
            entity_id=customer_id,
            actor_role="vendor",
            actor_id=vendor.profile_id,
            metadata={"fields": sorted(patch.keys())},
        )
    )
    return ApiSuccess(message="Customer updated", data=_public(updated))

"""Rider endpoints (T-015).

Two audiences share this prefix on purpose:

* a vendor reads ``GET /api/v1/riders`` to choose someone and assigns them through
  ``POST /api/v1/deliveries/{id}/assign-rider`` in the deliveries module;
* a rider works through ``/api/v1/riders/me/*`` and only ever sees the deliveries whose
  active assignment names them.

The server key bypasses RLS, so rider isolation is enforced here: every rider route loads
the active assignment and compares its ``rider_id`` with the caller before it reads or
writes anything. Another rider's delivery is a 404, not a 403, so the route does not
confirm that the delivery exists.

A rider is ``busy`` while an assignment is active. The terminal statuses (``delivered``,
``delivery_failed``) close the assignment and free the rider in the same request, so a
finished job never leaves someone stuck as busy or blocks a later reassignment.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Query

from app.api.deps import (
    RiderContext,
    VendorContext,
    get_auth_user,
    get_current_rider,
    get_current_vendor,
    get_repository,
)
from app.domain.audit import build_audit_event
from app.domain.rider import (
    closes_assignment,
    require_availability_change,
    require_issue_note,
    require_reportable_status,
)
from app.domain.verification import (
    DeliveryStatus,
    are_coords_expired,
    transition_delivery_status,
)
from app.infra.postgrest import PostgrestError
from app.infra.repository import Repository
from app.infra.supabase_auth import AuthUser
from app.schemas.common import ApiSuccess
from app.schemas.riders import (
    AssignmentView,
    ConfirmedDestination,
    IssueReported,
    RiderAvailabilityRequest,
    RiderDelivery,
    RiderDeliveryList,
    RiderIssueRequest,
    RiderList,
    RiderPublic,
    RiderRegistrationRequest,
    RiderStatusRequest,
)

router = APIRouter(prefix="/riders", tags=["riders"])


def _public(rider: dict[str, Any]) -> RiderPublic:
    profile = rider.get("profiles") or {}
    return RiderPublic(
        id=rider["id"],
        profile_id=rider["profile_id"],
        full_name=profile.get("full_name"),
        phone_number=profile.get("phone_number"),
        vehicle_type=rider.get("vehicle_type"),
        vehicle_registration=rider.get("vehicle_registration"),
        availability_status=str(rider.get("availability_status") or "offline"),
        is_active=bool(rider.get("is_active", True)),
        created_at=str(rider["created_at"]),
    )


def _confirmed_destination(address: dict[str, Any]) -> ConfirmedDestination | None:
    """Only a customer-confirmed, non-expired address is shown as a destination."""
    if address.get("verification_status") != "confirmed" or are_coords_expired(address):
        return None
    raw_landmarks = address.get("address_landmarks") or []
    landmarks = [
        str(item["landmark_name"])
        for item in raw_landmarks
        if isinstance(item, dict) and item.get("landmark_name")
    ]
    return ConfirmedDestination(
        formatted_address=address.get("formatted_address"),
        neighbourhood=address.get("neighbourhood"),
        latitude=address.get("latitude"),
        longitude=address.get("longitude"),
        precision_type=str(address.get("precision_type") or "unknown"),
        landmarks=landmarks,
    )


def _delivery_view(assignment: dict[str, Any]) -> RiderDelivery | None:
    delivery = assignment.get("deliveries")
    if not isinstance(delivery, dict) or not delivery:
        return None
    address = delivery.get("addresses") or {}
    customer = delivery.get("customers") or {}
    return RiderDelivery(
        id=delivery["id"],
        reference=str(delivery["reference"]),
        status=str(delivery["status"]),
        order_reference=delivery.get("order_reference"),
        delivery_notes=delivery.get("delivery_notes"),
        assignment_id=assignment["id"],
        assigned_at=str(assignment["assigned_at"]),
        assignment_notes=assignment.get("notes"),
        customer={
            "full_name": customer.get("full_name"),
            "phone_number": customer.get("phone_number"),
        },
        confirmed_destination=_confirmed_destination(address),
        original_description=str(address.get("original_description") or ""),
    )


def assignment_view(row: dict[str, Any]) -> AssignmentView:
    """One rider_assignments row as the vendor history sees it.

    Shared with the deliveries module, which serves the history, so the two sides cannot
    drift on which columns they expose.
    """
    rider = row.get("riders") or {}
    profile = rider.get("profiles") or {}
    return AssignmentView(
        id=row["id"],
        delivery_id=row["delivery_id"],
        rider_id=row["rider_id"],
        rider_name=profile.get("full_name"),
        status=str(row["status"]),
        notes=row.get("notes"),
        assigned_at=str(row["assigned_at"]),
        ended_at=row.get("ended_at"),
    )


async def _assignment_for_rider(
    repo: Repository, rider_id: str, delivery_id: str
) -> dict[str, Any]:
    """The caller's active assignment for this delivery, or a 404.

    Linear scan over the rider's own active assignments rather than a database query by
    delivery id: the comparison of ``rider_id`` happens in this function, so a delivery
    that belongs to someone else can never be returned here, whatever the id.
    """
    assignments = await repo.list_rider_assignments(rider_id, status="active")
    for assignment in assignments:
        delivery = assignment.get("deliveries") or {}
        if str(delivery.get("id")) == delivery_id and str(assignment["rider_id"]) == rider_id:
            return assignment
    raise HTTPException(status_code=404, detail="Delivery not found")


# ---------------------------------------------------------------------------
# Vendor: choose a rider
# ---------------------------------------------------------------------------


@router.get("", response_model=ApiSuccess[RiderList])
async def list_riders(
    vendor: Annotated[VendorContext, Depends(get_current_vendor)],
    repo: Annotated[Repository, Depends(get_repository)],
    availability: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> ApiSuccess[RiderList]:
    """Riders a vendor can assign, available ones first is left to the screen."""
    rows = await repo.list_riders(availability=availability, limit=limit, offset=offset)
    return ApiSuccess(
        message="Riders",
        data=RiderList(items=[_public(row) for row in rows], limit=limit, offset=offset),
        meta={"count": len(rows), "vendor_id": vendor.vendor_id},
    )


# ---------------------------------------------------------------------------
# Rider: registration and own profile
# ---------------------------------------------------------------------------


@router.post("", status_code=201, response_model=ApiSuccess[RiderPublic])
async def register_rider(
    payload: RiderRegistrationRequest,
    user: Annotated[AuthUser, Depends(get_auth_user)],
    repo: Annotated[Repository, Depends(get_repository)],
) -> ApiSuccess[RiderPublic]:
    """Register the calling account as a rider, mirroring POST /api/v1/vendors."""
    profile = await repo.get_profile(user.id)
    if profile is None:
        full_name = user.full_name or payload.full_name
        if not full_name:
            raise HTTPException(
                status_code=400,
                detail="full_name is required when the account has no profile yet",
            )
        try:
            profile = await repo.create_profile(
                profile_id=user.id,
                full_name=full_name,
                email=user.email,
                role="rider",
                phone_number=payload.phone_number,
            )
        except PostgrestError as error:
            if error.code != "23505":
                raise
            profile = await repo.get_profile(user.id)
            if profile is None:
                raise

    if profile.get("role") != "rider":
        raise HTTPException(
            status_code=403, detail="Only rider accounts can register as a rider"
        )
    if not profile.get("is_active", True):
        raise HTTPException(status_code=403, detail="This account is disabled")

    existing = await repo.get_rider_by_profile(user.id)
    if existing is not None:
        raise HTTPException(
            status_code=409, detail="A rider profile already exists for this account"
        )

    rider = await repo.create_rider(
        profile_id=user.id,
        vehicle_type=payload.vehicle_type,
        vehicle_registration=payload.vehicle_registration,
    )

    await repo.append_audit(
        build_audit_event(
            action="rider.registered",
            entity_type="riders",
            entity_id=str(rider["id"]),
            actor_role="rider",
            actor_id=str(profile["id"]),
            metadata={"vehicle_type": payload.vehicle_type},
        )
    )

    created = await repo.get_rider(str(rider["id"]))
    return ApiSuccess(message="Rider registered", data=_public(created or rider))


@router.get("/me", response_model=ApiSuccess[RiderPublic])
async def get_own_rider(
    rider: Annotated[RiderContext, Depends(get_current_rider)],
    repo: Annotated[Repository, Depends(get_repository)],
) -> ApiSuccess[RiderPublic]:
    """The caller's own rider row."""
    return ApiSuccess(
        message="Rider profile",
        data=_public({**rider.rider, "profiles": rider.profile}),
    )


@router.patch("/me", response_model=ApiSuccess[RiderPublic])
async def set_own_availability(
    payload: RiderAvailabilityRequest,
    rider: Annotated[RiderContext, Depends(get_current_rider)],
    repo: Annotated[Repository, Depends(get_repository)],
) -> ApiSuccess[RiderPublic]:
    """Go available or offline. A rider holding a delivery cannot go offline."""
    active = await repo.list_rider_assignments(rider.rider_id, status="active")
    require_availability_change(payload.availability_status, has_active_delivery=bool(active))

    if str(rider.rider.get("availability_status")) != payload.availability_status:
        await repo.update_rider(
            rider.rider_id, {"availability_status": payload.availability_status}
        )
        await repo.append_audit(
            build_audit_event(
                action="rider.availability_changed",
                entity_type="riders",
                entity_id=rider.rider_id,
                actor_role="rider",
                actor_id=rider.profile_id,
                metadata={"availability_status": payload.availability_status},
            )
        )

    return ApiSuccess(
        message="Availability updated",
        data=_public(
            {
                **rider.rider,
                "availability_status": payload.availability_status,
                "profiles": rider.profile,
            }
        ),
    )


# ---------------------------------------------------------------------------
# Rider: own deliveries
# ---------------------------------------------------------------------------


@router.get("/me/deliveries", response_model=ApiSuccess[RiderDeliveryList])
async def list_own_deliveries(
    rider: Annotated[RiderContext, Depends(get_current_rider)],
    repo: Annotated[Repository, Depends(get_repository)],
    include_completed: bool = Query(default=False),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> ApiSuccess[RiderDeliveryList]:
    """Deliveries assigned to the caller, newest assignment first.

    By default only active assignments are returned. Pass ``include_completed=true`` to
    also include finished deliveries (``delivered`` / ``delivery_failed``) that this rider
    closed; assignments that were ``reassigned`` away to another rider remain excluded.
    """
    if include_completed:
        assignments = await repo.list_rider_assignments(rider.rider_id, status=None)
        filtered = [
            row
            for row in assignments
            if row.get("status") == "active"
            or (
                row.get("status") == "unassigned"
                and (row.get("deliveries") or {}).get("status")
                in ("delivered", "delivery_failed")
            )
        ]
    else:
        filtered = await repo.list_rider_assignments(rider.rider_id, status="active")

    views = [view for row in filtered if (view := _delivery_view(row)) is not None]
    page = views[offset : offset + limit]
    return ApiSuccess(
        message="Your deliveries",
        data=RiderDeliveryList(items=page, limit=limit, offset=offset),
        meta={"count": len(page)},
    )


@router.get("/me/deliveries/{delivery_id}", response_model=ApiSuccess[RiderDelivery])
async def get_own_delivery(
    delivery_id: str,
    rider: Annotated[RiderContext, Depends(get_current_rider)],
    repo: Annotated[Repository, Depends(get_repository)],
) -> ApiSuccess[RiderDelivery]:
    assignments = await repo.list_rider_assignments(rider.rider_id, status=None)
    assignment: dict[str, Any] | None = None
    for candidate in assignments:
        delivery = candidate.get("deliveries") or {}
        if str(delivery.get("id")) != delivery_id or str(candidate["rider_id"]) != rider.rider_id:
            continue
        if candidate.get("status") == "active" or (
            candidate.get("status") == "unassigned"
            and delivery.get("status") in ("delivered", "delivery_failed")
        ):
            assignment = candidate
            break
    if assignment is None:
        raise HTTPException(status_code=404, detail="Delivery not found")
    view = _delivery_view(assignment)
    if view is None:
        raise HTTPException(status_code=404, detail="Delivery not found")
    return ApiSuccess(message="Delivery found", data=view)


@router.post(
    "/me/deliveries/{delivery_id}/status", response_model=ApiSuccess[RiderDelivery]
)
async def report_delivery_status(
    delivery_id: str,
    payload: RiderStatusRequest,
    rider: Annotated[RiderContext, Depends(get_current_rider)],
    repo: Annotated[Repository, Depends(get_repository)],
) -> ApiSuccess[RiderDelivery]:
    """Move the delivery along the execution chain the rider owns.

    ``picked_up``, ``in_transit``, ``arrived``, ``delivered`` and ``delivery_failed`` are
    the only targets; the transition table decides which of them is legal from where the
    delivery is now, so a rider cannot skip ``picked_up`` or reopen a finished delivery.
    """
    assignment = await _assignment_for_rider(repo, rider.rider_id, delivery_id)
    delivery = assignment.get("deliveries") or {}
    current = str(delivery["status"])
    require_reportable_status(payload.status)
    address = delivery.get("addresses") or {}

    transition_delivery_status(
        DeliveryStatus(current),
        DeliveryStatus(payload.status),
        verified_address=address.get("verification_status") == "confirmed",
    )

    await repo.update_delivery(delivery_id, {"status": payload.status})

    if closes_assignment(payload.status):
        # The job is over: close the assignment row and free the rider in the same call,
        # otherwise the rider stays busy with nothing to do and the delivery keeps an
        # active assignment that blocks any later reassignment.
        await repo.update_assignment(
            str(assignment["id"]),
            {"status": "unassigned", "ended_at": datetime.now(UTC).isoformat()},
        )
        await repo.update_rider(rider.rider_id, {"availability_status": "available"})

    await repo.append_audit(
        build_audit_event(
            action="delivery.status_changed",
            entity_type="deliveries",
            entity_id=delivery_id,
            actor_role="rider",
            actor_id=rider.profile_id,
            metadata={
                "from": current,
                "to": payload.status,
                "assignment_id": str(assignment["id"]),
            },
        )
    )

    updated = {**delivery, "status": payload.status}
    view = _delivery_view({**assignment, "deliveries": updated})
    if view is None:  # pragma: no cover - _delivery_view only returns None for a missing row
        raise HTTPException(status_code=404, detail="Delivery not found")
    if (
        closes_assignment(payload.status)
        and hasattr(repo, "get_vendor")
        and hasattr(repo, "create_notification")
        and delivery.get("vendor_id")
    ):
        vendor_row = await repo.get_vendor(str(delivery["vendor_id"]))
        if vendor_row and vendor_row.get("profile_id"):
            await repo.create_notification(
                profile_id=str(vendor_row["profile_id"]),
                delivery_id=delivery_id,
                title=f"Delivery {payload.status.replace('_', ' ')}",
                message=f"{delivery['reference']} was marked {payload.status.replace('_', ' ')}.",
                notification_type=f"delivery_{payload.status}",
            )
    return ApiSuccess(message="Delivery status updated", data=view)


@router.post(
    "/me/deliveries/{delivery_id}/report-issue", response_model=ApiSuccess[IssueReported]
)
async def report_issue(
    delivery_id: str,
    payload: RiderIssueRequest,
    rider: Annotated[RiderContext, Depends(get_current_rider)],
    repo: Annotated[Repository, Depends(get_repository)],
) -> ApiSuccess[IssueReported]:
    """Record why the rider cannot complete this delivery. Does not end the assignment."""
    assignment = await _assignment_for_rider(repo, rider.rider_id, delivery_id)
    delivery = assignment.get("deliveries") or {}
    note = require_issue_note(payload.note)
    reported_at = datetime.now(UTC)
    await repo.append_audit(
        build_audit_event(
            action="delivery.issue_reported",
            entity_type="deliveries",
            entity_id=delivery_id,
            actor_role="rider",
            actor_id=rider.profile_id,
            metadata={"note": note},
        )
    )
    if (
        hasattr(repo, "get_vendor")
        and hasattr(repo, "create_notification")
        and delivery.get("vendor_id")
    ):
        vendor_row = await repo.get_vendor(str(delivery["vendor_id"]))
        if vendor_row and vendor_row.get("profile_id"):
            await repo.create_notification(
                profile_id=str(vendor_row["profile_id"]),
                delivery_id=delivery_id,
                title="Rider reported an issue",
                message=f"{delivery.get('reference', 'Delivery')}: {note}",
                notification_type="delivery_issue_reported",
            )
    return ApiSuccess(
        message="Issue reported",
        data=IssueReported(
            delivery_id=delivery_id, note=note, reported_at=reported_at.isoformat()
        ),
    )

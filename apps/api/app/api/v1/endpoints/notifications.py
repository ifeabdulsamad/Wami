"""Notification endpoints for vendors and riders."""

from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Query

from app.api.deps import Actor, get_current_actor, get_repository
from app.infra.repository import Repository
from app.schemas.common import ApiSuccess
from app.schemas.notifications import NotificationList, NotificationView

router = APIRouter(prefix="/notifications", tags=["notifications"])


def _view(row: dict[str, Any]) -> NotificationView:
    return NotificationView(
        id=row["id"],
        delivery_id=row.get("delivery_id"),
        title=str(row.get("title") or ""),
        message=str(row.get("message") or ""),
        notification_type=row.get("notification_type"),
        is_read=bool(row.get("is_read", False)),
        created_at=str(row["created_at"]),
    )


@router.get("", response_model=ApiSuccess[NotificationList])
async def list_notifications(
    actor: Annotated[Actor, Depends(get_current_actor)],
    repo: Annotated[Repository, Depends(get_repository)],
    unread_only: bool = Query(default=False),
    limit: int = Query(default=30, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> ApiSuccess[NotificationList]:
    """List the caller's own notifications, newest first."""
    profile_id = str(actor.profile["id"])
    rows = await repo.list_notifications(
        profile_id, unread_only=unread_only, limit=limit, offset=offset
    )
    unread_count = sum(1 for row in rows if not row.get("is_read", False))
    items = [_view(row) for row in rows]
    return ApiSuccess(
        message="Notifications",
        data=NotificationList(
            items=items, unread_count=unread_count, limit=limit, offset=offset
        ),
        meta={"count": len(items), "unread_count": unread_count},
    )


@router.patch("/{notification_id}/read", response_model=ApiSuccess[NotificationView])
async def mark_read(
    notification_id: str,
    actor: Annotated[Actor, Depends(get_current_actor)],
    repo: Annotated[Repository, Depends(get_repository)],
) -> ApiSuccess[NotificationView]:
    """Mark one of the caller's own notifications as read."""
    profile_id = str(actor.profile["id"])
    row = await repo.get_notification(notification_id)
    if row is None or str(row["profile_id"]) != profile_id:
        raise HTTPException(status_code=404, detail="Notification not found")

    if not row.get("is_read", False):
        updated_rows = await repo.mark_notification_read(notification_id)
        row = updated_rows[0] if updated_rows else {**row, "is_read": True}

    return ApiSuccess(message="Notification marked read", data=_view(row))

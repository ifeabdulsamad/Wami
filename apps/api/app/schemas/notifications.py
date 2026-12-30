"""Notification schemas."""

from __future__ import annotations

from uuid import UUID

from pydantic import BaseModel


class NotificationView(BaseModel):
    id: UUID
    delivery_id: UUID | None = None
    title: str
    message: str
    notification_type: str | None = None
    is_read: bool
    created_at: str


class NotificationList(BaseModel):
    items: list[NotificationView]
    unread_count: int
    limit: int
    offset: int

"""Notification Pydantic schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel


class NotificationOutSchema(BaseModel):
    id: int
    userId: int
    title: str
    message: str
    type: str
    category: str | None = None
    isRead: bool
    link: str | None = None
    icon: str | None = None
    metadata: Any | None = None
    createdAt: datetime | None = None


class UnreadCountSchema(BaseModel):
    count: int

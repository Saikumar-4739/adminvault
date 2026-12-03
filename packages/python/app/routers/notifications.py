"""Notifications router matching /api/notifications/* endpoints."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import AuthenticatedUser, get_current_user
from app.services.notification_service import NotificationService

router = APIRouter(
    prefix="/notifications",
    tags=["Notifications"],
    dependencies=[Depends(get_current_user)],
)
notification_service = NotificationService()


@router.get("")
@router.get("/")
async def get_by_user(
    current_user: AuthenticatedUser = Depends(get_current_user),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_db),
) -> list[dict[str, Any]]:
    return await notification_service.get_by_user(
        db, current_user.userId, limit=limit, offset=offset
    )


@router.get("/unread-count")
async def get_unread_count(
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, int]:
    count = await notification_service.get_unread_count(db, current_user.userId)
    return {"count": count}


@router.post("/{notification_id}/read")
async def mark_as_read(
    notification_id: int,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    return await notification_service.mark_as_read(db, notification_id, current_user.userId)


@router.post("/mark-all-read")
async def mark_all_read(
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    return await notification_service.mark_all_read(db, current_user.userId)


@router.delete("/{notification_id}")
async def delete_notification(
    notification_id: int,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    return await notification_service.delete_notification(
        db, notification_id, current_user.userId
    )

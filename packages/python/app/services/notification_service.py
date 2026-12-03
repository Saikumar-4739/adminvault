"""Notifications business logic mirroring NestJS NotificationsService."""

from __future__ import annotations

from typing import Any

from sqlalchemy import delete, desc, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.enums import NotificationType
from app.core.responses import global_response
from app.models.notification import Notification
from app.sockets.gateway import send_notification_event


def _notification_to_dict(n: Notification) -> dict[str, Any]:
    return {
        "id": n.id,
        "userId": n.userId,
        "title": n.title,
        "message": n.message,
        "type": n.type,
        "category": n.category,
        "isRead": bool(n.isRead),
        "link": n.link,
        "icon": n.icon,
        "metadata": n.meta,
        "createdAt": n.createdAt,
    }


class NotificationService:
    """Service layer for persistent notifications + real-time Socket.IO emit."""

    async def create_notification(
        self,
        db: AsyncSession,
        user_id: int,
        *,
        title: str,
        message: str,
        type: NotificationType = NotificationType.INFO,
        category: str | None = None,
        link: str | None = None,
        icon: str | None = None,
        metadata: Any = None,
    ) -> dict[str, Any]:
        notification = Notification(
            userId=user_id,
            title=title,
            message=message,
            type=type.value if isinstance(type, NotificationType) else type,
            category=category,
            link=link,
            icon=icon,
            meta=metadata,
            isRead=False,
        )
        db.add(notification)
        await db.commit()
        await db.refresh(notification)

        await send_notification_event(
            user_id,
            {
                "id": str(notification.id),
                "type": notification.type,
                "title": notification.title,
                "message": notification.message,
                "link": notification.link,
                "icon": notification.icon,
                "read": notification.isRead,
                "userId": notification.userId,
            },
        )
        return _notification_to_dict(notification)

    async def get_by_user(
        self, db: AsyncSession, user_id: int, limit: int = 50, offset: int = 0
    ) -> list[dict[str, Any]]:
        result = await db.execute(
            select(Notification)
            .where(Notification.userId == user_id)
            .order_by(desc(Notification.createdAt))
            .limit(limit)
            .offset(offset)
        )
        return [_notification_to_dict(n) for n in result.scalars().all()]

    async def get_unread_count(self, db: AsyncSession, user_id: int) -> int:
        count = await db.scalar(
            select(func.count())
            .select_from(Notification)
            .where(Notification.userId == user_id, Notification.isRead.is_(False))
        )
        return int(count or 0)

    async def mark_as_read(
        self, db: AsyncSession, notification_id: int, user_id: int
    ) -> dict[str, Any]:
        await db.execute(
            update(Notification)
            .where(Notification.id == notification_id, Notification.userId == user_id)
            .values(isRead=True)
        )
        await db.commit()
        return global_response(True, 200, "Notification marked as read")

    async def mark_all_read(self, db: AsyncSession, user_id: int) -> dict[str, Any]:
        await db.execute(
            update(Notification)
            .where(Notification.userId == user_id, Notification.isRead.is_(False))
            .values(isRead=True)
        )
        await db.commit()
        return global_response(True, 200, "All notifications marked as read")

    async def delete_notification(
        self, db: AsyncSession, notification_id: int, user_id: int
    ) -> dict[str, Any]:
        await db.execute(
            delete(Notification).where(
                Notification.id == notification_id, Notification.userId == user_id
            )
        )
        await db.commit()
        return global_response(True, 200, "Notification deleted")

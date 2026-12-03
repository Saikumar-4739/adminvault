"""Tests for notifications endpoints."""

from __future__ import annotations

import hashlib

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.enums import NotificationType
from app.services.notification_service import NotificationService


async def test_notifications_lifecycle(client: AsyncClient, db_session: AsyncSession) -> None:
    pw = hashlib.sha256(b"Admin123!").hexdigest()
    await client.post(
        "/api/auth-users/registerUser",
        json={
            "fullName": "Notify User",
            "companyId": 1,
            "email": "notify@example.com",
            "password": pw,
            "role": "user",
        },
    )
    login = await client.post(
        "/api/auth-users/loginUser",
        json={"email": "notify@example.com", "password": pw},
    )
    login_data = login.json()
    user_id = login_data["userInfo"]["id"]
    headers = {"Authorization": f"Bearer {login_data['accessToken']}"}

    svc = NotificationService()
    n1 = await svc.create_notification(
        db_session,
        user_id,
        title="Welcome",
        message="Hello there",
        type=NotificationType.INFO,
    )
    n2 = await svc.create_notification(
        db_session,
        user_id,
        title="Alert",
        message="Check ticket",
        type=NotificationType.WARNING,
    )

    unread = await client.get("/api/notifications/unread-count", headers=headers)
    assert unread.json() == {"count": 2}

    items = await client.get("/api/notifications", headers=headers)
    assert len(items.json()) == 2

    await client.post(f"/api/notifications/{n1['id']}/read", headers=headers)
    unread_after_one = await client.get("/api/notifications/unread-count", headers=headers)
    assert unread_after_one.json() == {"count": 1}

    await client.post("/api/notifications/mark-all-read", headers=headers)
    unread_after_all = await client.get("/api/notifications/unread-count", headers=headers)
    assert unread_after_all.json() == {"count": 0}

    del_resp = await client.delete(f"/api/notifications/{n2['id']}", headers=headers)
    assert del_resp.json()["status"] is True
    items_after_del = await client.get("/api/notifications", headers=headers)
    assert len(items_after_del.json()) == 1

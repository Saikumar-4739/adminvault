"""Socket.IO AsyncServer matching NestJS AppWebSocketGateway (/ws) & TicketsGateway (/tickets)."""

from __future__ import annotations

import logging
from datetime import UTC, datetime
from typing import Any

import jwt
import socketio

from app.core.config import get_settings
from app.core.enums import WebSocketEvent
from app.core.security import decode_access_token

logger = logging.getLogger("adminvault.websocket")

settings = get_settings()

sio = socketio.AsyncServer(
    async_mode="asgi",
    cors_allowed_origins="*",
    logger=False,
    engineio_logger=False,
)

# userId -> set of connected session IDs on /ws
connected_users: dict[int, set[str]] = {}


def get_user_room(user_id: int) -> str:
    return f"user:{user_id}"


def get_company_room(company_id: int) -> str:
    return f"company:{company_id}"


def get_role_room(role_id: Any) -> str:
    return f"role:{role_id}"


def _extract_token(environ: dict[str, Any], auth: Any) -> str | None:
    if isinstance(auth, dict) and auth.get("token"):
        return str(auth["token"])

    # Headers in ASGI scope
    asgi_scope = environ.get("asgi.scope") or {}
    for key, value in asgi_scope.get("headers", []):
        if key.lower() == b"authorization":
            header_val = value.decode("utf-8", errors="ignore")
            if header_val.startswith("Bearer "):
                return header_val[7:]

    query_string = environ.get("QUERY_STRING", "")
    if query_string:
        for part in query_string.split("&"):
            if part.startswith("token="):
                return part[6:]

    return None


@sio.on("connect", namespace="/ws")
async def ws_connect(sid: str, environ: dict[str, Any], auth: Any = None) -> bool:
    token = _extract_token(environ, auth)
    if not token:
        logger.warning("WebSocket connection rejected (%s): No token provided", sid)
        return False

    try:
        payload = decode_access_token(token)
    except jwt.PyJWTError as exc:
        logger.warning("WebSocket connection rejected (%s): Invalid token (%s)", sid, exc)
        return False

    user_id = int(payload["sub"])
    email = str(payload.get("email", ""))
    company_id = payload.get("companyId")
    role_id = payload.get("roleId")

    await sio.save_session(
        sid,
        {
            "userId": user_id,
            "email": email,
            "companyId": company_id,
            "roleId": role_id,
        },
        namespace="/ws",
    )

    user_room = get_user_room(user_id)
    await sio.enter_room(sid, user_room, namespace="/ws")
    if company_id:
        await sio.enter_room(sid, get_company_room(int(company_id)), namespace="/ws")
    if role_id:
        await sio.enter_room(sid, get_role_room(role_id), namespace="/ws")

    connected_users.setdefault(user_id, set()).add(sid)

    now_iso = datetime.now(UTC).isoformat()
    await sio.emit(
        WebSocketEvent.USER_ONLINE.value,
        {"userId": user_id, "timestamp": now_iso},
        room=user_room,
        namespace="/ws",
    )
    await sio.emit(
        WebSocketEvent.CONNECTION_EVENT.value,
        {
            "userId": user_id,
            "username": email.split("@")[0] if email else "user",
            "email": email,
            "socketId": sid,
            "timestamp": now_iso,
            "eventType": "connected",
        },
        namespace="/ws",
    )
    return True


@sio.on("disconnect", namespace="/ws")
async def ws_disconnect(sid: str) -> None:
    session = await sio.get_session(sid, namespace="/ws")
    user_id = session.get("userId") if session else None
    email = session.get("email") if session else None

    if user_id:
        sockets = connected_users.get(user_id)
        if sockets:
            sockets.discard(sid)
            if not sockets:
                connected_users.pop(user_id, None)
                await sio.emit(
                    WebSocketEvent.USER_OFFLINE.value,
                    {"userId": user_id, "timestamp": datetime.now(UTC).isoformat()},
                    room=get_user_room(user_id),
                    namespace="/ws",
                )
        if email:
            await sio.emit(
                WebSocketEvent.CONNECTION_EVENT.value,
                {
                    "userId": user_id,
                    "username": email.split("@")[0],
                    "email": email,
                    "socketId": sid,
                    "timestamp": datetime.now(UTC).isoformat(),
                    "eventType": "disconnected",
                },
                namespace="/ws",
            )


@sio.on("subscribe:notifications", namespace="/ws")
async def ws_subscribe_notifications(sid: str) -> dict[str, Any]:
    return {"event": "subscribed", "data": {"channel": "notifications"}}


@sio.on("unsubscribe:notifications", namespace="/ws")
async def ws_unsubscribe_notifications(sid: str) -> dict[str, Any]:
    return {"event": "unsubscribed", "data": {"channel": "notifications"}}


@sio.on(WebSocketEvent.NOTIFICATION_READ.value, namespace="/ws")
async def ws_notification_read(sid: str, data: dict[str, Any]) -> dict[str, Any]:
    return {"event": "notification:read:success", "data": data}


@sio.on("ping", namespace="/ws")
async def ws_ping(sid: str, data: dict[str, Any] | None = None) -> dict[str, Any]:
    sent_at = (data or {}).get("sentAt")
    return {
        "event": "pong",
        "data": {"timestamp": datetime.now(UTC).isoformat(), "sentAt": sent_at},
    }


@sio.on("joinUser", namespace="/tickets")
async def tickets_join_user(sid: str, data: dict[str, Any]) -> None:
    if data and "userId" in data:
        await sio.enter_room(sid, f"user_{data['userId']}", namespace="/tickets")


@sio.on("joinAdmins", namespace="/tickets")
async def tickets_join_admins(sid: str) -> None:
    await sio.enter_room(sid, "admin_room", namespace="/tickets")


@sio.on("joinTicket", namespace="/tickets")
async def tickets_join_ticket(sid: str, data: dict[str, Any]) -> None:
    if data and "ticketId" in data:
        await sio.enter_room(sid, f"ticket_{data['ticketId']}", namespace="/tickets")


async def emit_to_user(user_id: int, event: str, data: dict[str, Any]) -> None:
    try:
        await sio.emit(
            event,
            {**data, "timestamp": datetime.now(UTC).isoformat()},
            room=get_user_room(user_id),
            namespace="/ws",
        )
    except Exception as exc:  # pragma: no cover
        logger.error("Failed to emit %s to user %s: %s", event, user_id, exc)


async def emit_to_company(company_id: int, event: str, data: dict[str, Any]) -> None:
    try:
        await sio.emit(
            event,
            {**data, "timestamp": datetime.now(UTC).isoformat()},
            room=get_company_room(company_id),
            namespace="/ws",
        )
    except Exception as exc:  # pragma: no cover
        logger.error("Failed to emit %s to company %s: %s", event, company_id, exc)


async def send_notification_event(user_id: int, notification: dict[str, Any]) -> None:
    await emit_to_user(user_id, WebSocketEvent.NOTIFICATION.value, notification)

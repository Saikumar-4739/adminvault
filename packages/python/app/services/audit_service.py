"""Live activity audit log service + Socket.IO real-time streaming."""

from __future__ import annotations

import logging
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import desc, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.responses import global_response
from app.models.dynamic import AuditLog
from app.sockets.gateway import sio

logger = logging.getLogger("adminvault.audit")


def _audit_to_dict(row: AuditLog) -> dict[str, Any]:
    return {
        "id": row.id,
        "companyId": row.company_id,
        "userId": row.user_id,
        "userEmail": row.user_email,
        "userName": row.user_name,
        "action": row.action,
        "module": row.module,
        "entityType": row.entity_type,
        "entityId": row.entity_id,
        "details": row.details,
        "ipAddress": row.ip_address,
        "createdAt": row.created_at.isoformat() if row.created_at else None,
    }


async def record_audit(
    db: AsyncSession,
    *,
    action: str,
    module: str,
    company_id: int | None = None,
    user_id: int | None = None,
    user_email: str | None = None,
    user_name: str | None = None,
    entity_type: str | None = None,
    entity_id: str | int | None = None,
    details: dict[str, Any] | None = None,
    ip_address: str | None = None,
    commit: bool = True,
) -> dict[str, Any] | None:
    """Persist an audit log entry and broadcast it over /ws Socket.IO."""
    try:
        entry = AuditLog(
            company_id=company_id,
            user_id=user_id,
            user_email=user_email,
            user_name=user_name,
            action=action,
            module=module,
            entity_type=entity_type,
            entity_id=str(entity_id) if entity_id is not None else None,
            details=details,
            ip_address=ip_address,
        )
        db.add(entry)
        if commit:
            await db.commit()
            await db.refresh(entry)
        else:
            await db.flush()

        payload = _audit_to_dict(entry)
        try:
            await sio.emit("audit:created", payload, namespace="/ws")
        except Exception as emit_exc:  # pragma: no cover
            logger.debug("Socket.IO audit emit skipped: %s", emit_exc)
        return payload
    except Exception as exc:
        logger.warning("Failed to record audit log (%s.%s): %s", module, action, exc)
        return None


class AuditService:
    """Query and manage audit logs."""

    async def list_logs(
        self,
        db: AsyncSession,
        *,
        company_id: int | None = None,
        module: str | None = None,
        action: str | None = None,
        search: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> dict[str, Any]:
        stmt = select(AuditLog)
        count_stmt = select(func.count()).select_from(AuditLog)

        filters = []
        if company_id is not None:
            filters.append(
                or_(AuditLog.company_id == company_id, AuditLog.company_id.is_(None))
            )
        if module:
            filters.append(AuditLog.module == module)
        if action:
            filters.append(AuditLog.action == action)
        if search:
            pattern = f"%{search}%"
            filters.append(
                or_(
                    AuditLog.action.ilike(pattern),
                    AuditLog.module.ilike(pattern),
                    AuditLog.user_email.ilike(pattern),
                    AuditLog.user_name.ilike(pattern),
                    AuditLog.entity_type.ilike(pattern),
                )
            )

        if filters:
            stmt = stmt.where(*filters)
            count_stmt = count_stmt.where(*filters)

        total = int(await db.scalar(count_stmt) or 0)
        rows = (
            await db.execute(
                stmt.order_by(desc(AuditLog.id)).limit(limit).offset(offset)
            )
        ).scalars().all()

        return {
            "status": True,
            "code": 0,
            "message": "Audit logs retrieved",
            "data": {
                "items": [_audit_to_dict(r) for r in rows],
                "total": total,
                "limit": limit,
                "offset": offset,
            },
        }

    async def get_stats(
        self, db: AsyncSession, *, company_id: int | None = None
    ) -> dict[str, Any]:
        base_filter = (
            [or_(AuditLog.company_id == company_id, AuditLog.company_id.is_(None))]
            if company_id is not None
            else []
        )
        total = int(
            await db.scalar(select(func.count()).select_from(AuditLog).where(*base_filter))
            or 0
        )

        since_24h = datetime.now(UTC).replace(tzinfo=None) - timedelta(hours=24)
        last_24h = int(
            await db.scalar(
                select(func.count())
                .select_from(AuditLog)
                .where(*base_filter, AuditLog.created_at >= since_24h)
            )
            or 0
        )

        by_module_rows = (
            await db.execute(
                select(AuditLog.module, func.count().label("cnt"))
                .where(*base_filter)
                .group_by(AuditLog.module)
                .order_by(desc("cnt"))
            )
        ).all()

        by_action_rows = (
            await db.execute(
                select(AuditLog.action, func.count().label("cnt"))
                .where(*base_filter)
                .group_by(AuditLog.action)
                .order_by(desc("cnt"))
                .limit(8)
            )
        ).all()

        return global_response(
            True,
            0,
            "Audit stats retrieved",
            {
                "total": total,
                "last24h": last_24h,
                "byModule": [{"module": m, "count": int(c)} for m, c in by_module_rows],
                "byAction": [{"action": a, "count": int(c)} for a, c in by_action_rows],
            },
        )

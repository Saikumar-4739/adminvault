"""Live Activity Audit Logs router (/api/audit-logs/*)."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.responses import error_to_response, global_response
from app.core.security import AuthenticatedUser, get_current_user
from app.schemas.dynamic import AuditLogCreateSchema
from app.services.audit_service import AuditService, record_audit

router = APIRouter(
    prefix="/audit-logs",
    tags=["Live Activity Audit Logs"],
    dependencies=[Depends(get_current_user)],
)
audit_service = AuditService()


@router.get("")
@router.get("/")
async def list_audit_logs(
    module: str | None = Query(default=None),
    action: str | None = Query(default=None),
    search: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    try:
        return await audit_service.list_logs(
            db,
            company_id=current_user.companyId,
            module=module,
            action=action,
            search=search,
            limit=limit,
            offset=offset,
        )
    except Exception as exc:
        return error_to_response(exc)


@router.get("/stats")
async def get_audit_stats(
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    try:
        return await audit_service.get_stats(db, company_id=current_user.companyId)
    except Exception as exc:
        return error_to_response(exc)


@router.post("")
@router.post("/")
async def create_audit_log(
    req: AuditLogCreateSchema,
    request: Request,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    try:
        ip = request.client.host if request.client else None
        entry = await record_audit(
            db,
            action=req.action,
            module=req.module,
            company_id=current_user.companyId,
            user_id=current_user.userId,
            user_email=current_user.email,
            entity_type=req.entityType,
            entity_id=req.entityId,
            details=req.details,
            ip_address=ip,
        )
        return global_response(True, 0, "Audit event recorded", entry)
    except Exception as exc:
        return error_to_response(exc)

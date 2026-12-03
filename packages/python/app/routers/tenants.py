"""Multi-tenant settings, cross-tenant overview, and compliance reports router (/api/tenants/*)."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.enums import UserRoleEnum
from app.core.responses import error_to_response
from app.core.security import AuthenticatedUser, get_current_user, require_roles
from app.schemas.enterprise import TenantSettingsUpdateSchema
from app.services.tenants_service import TenantsService

router = APIRouter(
    prefix="/tenants",
    tags=["Multi-Tenant & Compliance"],
    dependencies=[Depends(get_current_user)],
)
tenants_service = TenantsService()
admin_guard = require_roles(
    UserRoleEnum.ADMIN, UserRoleEnum.SUPER_ADMIN, UserRoleEnum.SITE_ADMIN
)


@router.get("/settings")
async def get_settings(
    companyId: int | None = Query(default=None),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    try:
        cid = companyId or current_user.companyId or 1
        return await tenants_service.get_settings(db, cid)
    except Exception as exc:
        return error_to_response(exc)


@router.put("/settings")
async def update_settings(
    req: TenantSettingsUpdateSchema,
    current_user: AuthenticatedUser = Depends(admin_guard),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    try:
        return await tenants_service.update_settings(db, req, current_user)
    except Exception as exc:
        return error_to_response(exc)


@router.get("/overview")
async def get_overview(
    _: AuthenticatedUser = Depends(admin_guard),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    try:
        return await tenants_service.get_cross_tenant_overview(db)
    except Exception as exc:
        return error_to_response(exc)


@router.get("/compliance-report")
async def get_compliance_report(
    companyId: int | None = Query(default=None),
    current_user: AuthenticatedUser = Depends(admin_guard),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    try:
        cid = companyId or current_user.companyId or 1
        return await tenants_service.get_compliance_report(db, cid)
    except Exception as exc:
        return error_to_response(exc)

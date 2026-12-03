"""Custom Fields router (/api/custom-fields/*)."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.enums import UserRoleEnum
from app.core.responses import error_to_response
from app.core.security import AuthenticatedUser, get_current_user, require_roles
from app.schemas.dynamic import (
    CustomFieldCreateSchema,
    CustomFieldUpdateSchema,
    CustomFieldValuesUpsertSchema,
)
from app.services.custom_fields_service import CustomFieldsService

router = APIRouter(
    prefix="/custom-fields",
    tags=["Dynamic Custom Fields"],
    dependencies=[Depends(get_current_user)],
)
custom_fields_service = CustomFieldsService()
admin_guard = require_roles(
    UserRoleEnum.ADMIN, UserRoleEnum.SUPER_ADMIN, UserRoleEnum.SITE_ADMIN
)


@router.get("/definitions")
async def list_definitions(
    entityType: str | None = Query(default=None),
    includeInactive: bool = Query(default=False),
    companyId: int | None = Query(default=None),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    try:
        cid = companyId or current_user.companyId or 1
        return await custom_fields_service.list_definitions(
            db,
            company_id=cid,
            entity_type=entityType,
            include_inactive=includeInactive,
        )
    except Exception as exc:
        return error_to_response(exc)


@router.post("/definitions")
async def create_definition(
    req: CustomFieldCreateSchema,
    current_user: AuthenticatedUser = Depends(admin_guard),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    try:
        return await custom_fields_service.create_definition(db, req, current_user)
    except Exception as exc:
        return error_to_response(exc)


@router.put("/definitions/{field_id}")
async def update_definition(
    field_id: int,
    req: CustomFieldUpdateSchema,
    current_user: AuthenticatedUser = Depends(admin_guard),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    try:
        return await custom_fields_service.update_definition(
            db, field_id, req, current_user
        )
    except Exception as exc:
        return error_to_response(exc)


@router.delete("/definitions/{field_id}")
async def delete_definition(
    field_id: int,
    current_user: AuthenticatedUser = Depends(admin_guard),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    try:
        return await custom_fields_service.delete_definition(db, field_id, current_user)
    except Exception as exc:
        return error_to_response(exc)


@router.get("/values")
async def get_values(
    entityType: str = Query(...),
    recordId: str = Query(...),
    companyId: int | None = Query(default=None),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    try:
        cid = companyId or current_user.companyId or 1
        return await custom_fields_service.get_values(
            db, company_id=cid, entity_type=entityType, record_id=recordId
        )
    except Exception as exc:
        return error_to_response(exc)


@router.post("/values")
async def upsert_values(
    req: CustomFieldValuesUpsertSchema,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    try:
        return await custom_fields_service.upsert_values(db, req, current_user)
    except Exception as exc:
        return error_to_response(exc)

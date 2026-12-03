"""Dynamic Role & Menu Permissions router (/api/role-menus/*)."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.enums import UserRoleEnum
from app.core.responses import error_to_response
from app.core.security import AuthenticatedUser, get_current_user, require_roles
from app.schemas.dynamic import RoleMenuUpdateSchema
from app.services.role_menus_service import RoleMenusService

router = APIRouter(
    prefix="/role-menus",
    tags=["Role & Menu Permissions"],
    dependencies=[Depends(get_current_user)],
)
role_menus_service = RoleMenusService()
admin_guard = require_roles(
    UserRoleEnum.ADMIN, UserRoleEnum.SUPER_ADMIN, UserRoleEnum.SITE_ADMIN
)


@router.get("")
@router.get("/")
async def get_all_role_menus(
    _: AuthenticatedUser = Depends(admin_guard),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    try:
        return await role_menus_service.get_all_role_menus(db)
    except Exception as exc:
        return error_to_response(exc)


@router.get("/{role}")
async def get_role_menu(
    role: str,
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    try:
        return await role_menus_service.get_role_menu(db, role)
    except Exception as exc:
        return error_to_response(exc)


@router.put("/{role}")
async def update_role_menus(
    role: str,
    req: RoleMenuUpdateSchema,
    current_user: AuthenticatedUser = Depends(admin_guard),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    try:
        return await role_menus_service.update_role_menus(
            db, role, req.menus, current_user
        )
    except Exception as exc:
        return error_to_response(exc)


@router.post("/{role}/reset")
async def reset_role_menus(
    role: str,
    current_user: AuthenticatedUser = Depends(admin_guard),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    try:
        return await role_menus_service.reset_role_menus(db, role, current_user)
    except Exception as exc:
        return error_to_response(exc)

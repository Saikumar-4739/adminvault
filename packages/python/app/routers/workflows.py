"""Workflows router (/api/workflows/*): automation recipes, checklists, and JIT access."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.enums import UserRoleEnum
from app.core.responses import error_to_response
from app.core.security import AuthenticatedUser, get_current_user, require_roles
from app.schemas.enterprise import (
    ChecklistCreateSchema,
    ChecklistUpdateSchema,
    JitRequestCreateSchema,
    RecipeCreateSchema,
)
from app.services.workflows_service import WorkflowsService

router = APIRouter(
    prefix="/workflows",
    tags=["Workflows & JIT Access"],
    dependencies=[Depends(get_current_user)],
)
workflows_service = WorkflowsService()
admin_guard = require_roles(
    UserRoleEnum.ADMIN, UserRoleEnum.SUPER_ADMIN, UserRoleEnum.SITE_ADMIN
)


@router.get("/recipes")
async def list_recipes(
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    try:
        return await workflows_service.list_recipes(db, current_user.companyId or 1)
    except Exception as exc:
        return error_to_response(exc)


@router.post("/recipes")
async def create_recipe(
    req: RecipeCreateSchema,
    current_user: AuthenticatedUser = Depends(admin_guard),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    try:
        return await workflows_service.create_recipe(db, req, current_user)
    except Exception as exc:
        return error_to_response(exc)


@router.post("/recipes/{recipe_id}/trigger")
async def trigger_recipe(
    recipe_id: int,
    current_user: AuthenticatedUser = Depends(admin_guard),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    try:
        return await workflows_service.trigger_recipe(db, recipe_id, current_user)
    except Exception as exc:
        return error_to_response(exc)


@router.delete("/recipes/{recipe_id}")
async def delete_recipe(
    recipe_id: int,
    current_user: AuthenticatedUser = Depends(admin_guard),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    try:
        return await workflows_service.delete_recipe(db, recipe_id, current_user)
    except Exception as exc:
        return error_to_response(exc)


@router.get("/checklists")
async def list_checklists(
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    try:
        return await workflows_service.list_checklists(db, current_user.companyId or 1)
    except Exception as exc:
        return error_to_response(exc)


@router.post("/checklists")
async def create_checklist(
    req: ChecklistCreateSchema,
    current_user: AuthenticatedUser = Depends(admin_guard),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    try:
        return await workflows_service.create_checklist(db, req, current_user)
    except Exception as exc:
        return error_to_response(exc)


@router.put("/checklists/{checklist_id}")
async def update_checklist(
    checklist_id: int,
    req: ChecklistUpdateSchema,
    current_user: AuthenticatedUser = Depends(admin_guard),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    try:
        return await workflows_service.update_checklist(
            db, checklist_id, req.tasks, current_user
        )
    except Exception as exc:
        return error_to_response(exc)


@router.get("/jit")
async def list_jit(
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    try:
        return await workflows_service.list_jit_requests(db, current_user.companyId or 1)
    except Exception as exc:
        return error_to_response(exc)


@router.post("/jit")
async def create_jit(
    req: JitRequestCreateSchema,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    try:
        return await workflows_service.create_jit_request(db, req, current_user)
    except Exception as exc:
        return error_to_response(exc)


@router.post("/jit/{jit_id}/approve")
async def approve_jit(
    jit_id: int,
    current_user: AuthenticatedUser = Depends(admin_guard),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    try:
        return await workflows_service.approve_jit_request(db, jit_id, current_user)
    except Exception as exc:
        return error_to_response(exc)


@router.post("/jit/{jit_id}/revoke")
async def revoke_jit(
    jit_id: int,
    current_user: AuthenticatedUser = Depends(admin_guard),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    try:
        return await workflows_service.revoke_jit_request(db, jit_id, current_user)
    except Exception as exc:
        return error_to_response(exc)

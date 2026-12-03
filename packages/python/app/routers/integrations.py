"""Integrations router (/api/integrations/*): API keys & outbound webhooks."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.enums import UserRoleEnum
from app.core.responses import error_to_response
from app.core.security import AuthenticatedUser, get_current_user, require_roles
from app.schemas.enterprise import ApiKeyCreateSchema, WebhookCreateSchema
from app.services.integrations_service import IntegrationsService

router = APIRouter(
    prefix="/integrations",
    tags=["Integrations & APIs"],
    dependencies=[Depends(get_current_user)],
)
integrations_service = IntegrationsService()
admin_guard = require_roles(
    UserRoleEnum.ADMIN, UserRoleEnum.SUPER_ADMIN, UserRoleEnum.SITE_ADMIN
)


@router.get("/api-keys")
async def list_api_keys(
    current_user: AuthenticatedUser = Depends(admin_guard),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    try:
        return await integrations_service.list_api_keys(db, current_user.companyId or 1)
    except Exception as exc:
        return error_to_response(exc)


@router.post("/api-keys")
async def create_api_key(
    req: ApiKeyCreateSchema,
    current_user: AuthenticatedUser = Depends(admin_guard),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    try:
        return await integrations_service.create_api_key(db, req, current_user)
    except Exception as exc:
        return error_to_response(exc)


@router.delete("/api-keys/{key_id}")
async def delete_api_key(
    key_id: int,
    current_user: AuthenticatedUser = Depends(admin_guard),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    try:
        return await integrations_service.delete_api_key(db, key_id, current_user)
    except Exception as exc:
        return error_to_response(exc)


@router.get("/webhooks")
async def list_webhooks(
    current_user: AuthenticatedUser = Depends(admin_guard),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    try:
        return await integrations_service.list_webhooks(db, current_user.companyId or 1)
    except Exception as exc:
        return error_to_response(exc)


@router.post("/webhooks")
async def create_webhook(
    req: WebhookCreateSchema,
    current_user: AuthenticatedUser = Depends(admin_guard),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    try:
        return await integrations_service.create_webhook(db, req, current_user)
    except Exception as exc:
        return error_to_response(exc)


@router.post("/webhooks/{webhook_id}/test")
async def test_webhook(
    webhook_id: int,
    current_user: AuthenticatedUser = Depends(admin_guard),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    try:
        return await integrations_service.test_webhook(db, webhook_id, current_user)
    except Exception as exc:
        return error_to_response(exc)


@router.delete("/webhooks/{webhook_id}")
async def delete_webhook(
    webhook_id: int,
    current_user: AuthenticatedUser = Depends(admin_guard),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    try:
        return await integrations_service.delete_webhook(db, webhook_id, current_user)
    except Exception as exc:
        return error_to_response(exc)

"""IAM router (/api/iam/*): user suspension, force logout, sessions, TOTP MFA."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.enums import UserRoleEnum
from app.core.responses import error_to_response
from app.core.security import AuthenticatedUser, get_current_user, require_roles
from app.schemas.enterprise import MfaVerifySchema, UserStatusUpdateSchema
from app.services.iam_service import IamService

router = APIRouter(
    prefix="/iam",
    tags=["IAM & Security"],
    dependencies=[Depends(get_current_user)],
)
iam_service = IamService()
admin_guard = require_roles(
    UserRoleEnum.ADMIN, UserRoleEnum.SUPER_ADMIN, UserRoleEnum.SITE_ADMIN
)


@router.post("/users/{user_id}/status")
async def set_user_status(
    user_id: int,
    req: UserStatusUpdateSchema,
    current_user: AuthenticatedUser = Depends(admin_guard),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    try:
        return await iam_service.set_user_status(db, user_id, req.status, current_user)
    except Exception as exc:
        return error_to_response(exc)


@router.post("/users/{user_id}/force-logout")
async def force_logout(
    user_id: int,
    current_user: AuthenticatedUser = Depends(admin_guard),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    try:
        return await iam_service.force_logout_user(db, user_id, current_user)
    except Exception as exc:
        return error_to_response(exc)


@router.get("/sessions")
async def list_sessions(
    companyId: int | None = Query(default=None),
    current_user: AuthenticatedUser = Depends(admin_guard),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    try:
        cid = companyId if companyId is not None else current_user.companyId
        return await iam_service.list_sessions(db, company_id=cid)
    except Exception as exc:
        return error_to_response(exc)


@router.delete("/sessions/{token_id}")
async def revoke_session(
    token_id: int,
    current_user: AuthenticatedUser = Depends(admin_guard),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    try:
        return await iam_service.revoke_session(db, token_id, current_user)
    except Exception as exc:
        return error_to_response(exc)


@router.get("/mfa/status")
async def get_mfa_status(
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    try:
        return await iam_service.get_mfa_status(db, current_user.userId)
    except Exception as exc:
        return error_to_response(exc)


@router.post("/mfa/setup")
async def setup_mfa(
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    try:
        return await iam_service.setup_mfa(db, current_user)
    except Exception as exc:
        return error_to_response(exc)


@router.post("/mfa/verify")
async def verify_mfa(
    req: MfaVerifySchema,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    try:
        return await iam_service.verify_and_enable_mfa(db, req.code, current_user)
    except Exception as exc:
        return error_to_response(exc)


@router.post("/mfa/disable")
async def disable_mfa(
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    try:
        return await iam_service.disable_mfa(db, current_user)
    except Exception as exc:
        return error_to_response(exc)

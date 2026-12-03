"""Auth Users router matching /api/auth-users/* endpoints."""

from __future__ import annotations

from typing import Any
from urllib.parse import urlencode

import httpx
from fastapi import APIRouter, Depends, Query
from fastapi.responses import RedirectResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.database import get_db
from app.core.responses import error_to_response, global_response
from app.core.security import AuthenticatedUser, get_current_user
from app.schemas.auth import (
    AccessRequestIdSchema,
    DeleteUserSchema,
    ForgotPasswordSchema,
    LoginUserSchema,
    LogoutUserSchema,
    RefreshTokenSchema,
    RegisterUserSchema,
    RequestAccessSchema,
    ResetPasswordSchema,
    UpdateUserSchema,
    VerifyPasswordSchema,
)
from app.schemas.common import IdRequestSchema
from app.services.auth_service import AuthService

router = APIRouter(prefix="/auth-users", tags=["Auth Users"])
auth_service = AuthService()


@router.post("/registerUser")
async def register_user(
    req: RegisterUserSchema,
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    try:
        return await auth_service.register_user(db, req)
    except Exception as exc:
        return error_to_response(exc)


@router.post("/loginUser")
async def login_user(
    req: LoginUserSchema,
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    try:
        return await auth_service.login_user(db, req)
    except Exception as exc:
        return error_to_response(exc)


@router.post("/refresh-token")
async def refresh_token(
    req: RefreshTokenSchema,
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    try:
        return await auth_service.refresh_token(db, req)
    except Exception as exc:
        return error_to_response(exc)


@router.post("/logOutUser")
async def logout_user(
    req: LogoutUserSchema,
    _: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    try:
        return await auth_service.logout_user(db, req)
    except Exception as exc:
        return error_to_response(exc)


@router.post("/updateUser")
async def update_user(
    req: UpdateUserSchema,
    _: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    try:
        return await auth_service.update_user(db, req)
    except Exception as exc:
        return error_to_response(exc)


@router.post("/deleteUser")
async def delete_user(
    req: DeleteUserSchema,
    _: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    try:
        return await auth_service.delete_user(db, req)
    except Exception as exc:
        return error_to_response(exc)


@router.post("/getAllUsers")
async def get_all_users(
    req: IdRequestSchema,
    _: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    try:
        return await auth_service.get_all_users(db, req.id)
    except Exception as exc:
        return error_to_response(exc)


@router.post("/requestAccess")
async def request_access(
    req: RequestAccessSchema,
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    try:
        return await auth_service.request_access(db, req)
    except Exception as exc:
        return error_to_response(exc)


@router.post("/forgot-password")
async def forgot_password(
    req: ForgotPasswordSchema,
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    try:
        return await auth_service.forgot_password(db, req)
    except Exception as exc:
        return error_to_response(exc)


@router.post("/reset-password")
async def reset_password(
    req: ResetPasswordSchema,
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    try:
        return await auth_service.reset_password(db, req)
    except Exception as exc:
        return error_to_response(exc)


@router.get("/getAccessRequests")
async def get_access_requests(
    _: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    try:
        return await auth_service.get_access_requests(db)
    except Exception as exc:
        return error_to_response(exc)


@router.post("/closeAccessRequest")
async def close_access_request(
    req: AccessRequestIdSchema,
    _: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    try:
        return await auth_service.close_access_request(db, req.id)
    except Exception as exc:
        return error_to_response(exc)


@router.post("/deleteAccessRequest")
async def delete_access_request(
    req: AccessRequestIdSchema,
    _: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    try:
        return await auth_service.delete_access_request(db, req.id)
    except Exception as exc:
        return error_to_response(exc)


@router.post("/verify-password")
async def verify_password(
    req: VerifyPasswordSchema,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    try:
        is_valid = await auth_service.verify_password(db, current_user.userId, req.password)
        if is_valid:
            return global_response(True, 0, "Password verified")
        return global_response(False, 1, "Invalid password")
    except Exception as exc:
        return error_to_response(exc)


@router.get("/getMe")
async def get_me(
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    try:
        return await auth_service.get_me(db, current_user.userId)
    except Exception as exc:
        return error_to_response(exc)


@router.get("/google")
async def google_auth() -> RedirectResponse:
    settings = get_settings()
    params = urlencode(
        {
            "client_id": settings.google_client_id or "",
            "redirect_uri": settings.google_callback_url,
            "response_type": "code",
            "scope": "openid email profile",
            "access_type": "offline",
        }
    )
    return RedirectResponse(url=f"https://accounts.google.com/o/oauth2/v2/auth?{params}")


@router.get("/google/callback")
async def google_auth_callback(
    code: str | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
) -> RedirectResponse:
    settings = get_settings()
    if not code or not settings.google_client_id or not settings.google_client_secret:
        return RedirectResponse(url=f"{settings.frontend_url}/login?error=auth_failed")

    try:
        async with httpx.AsyncClient(timeout=15) as client:
            token_resp = await client.post(
                "https://oauth2.googleapis.com/token",
                data={
                    "code": code,
                    "client_id": settings.google_client_id,
                    "client_secret": settings.google_client_secret,
                    "redirect_uri": settings.google_callback_url,
                    "grant_type": "authorization_code",
                },
            )
            token_resp.raise_for_status()
            access_token = token_resp.json()["access_token"]

            profile_resp = await client.get(
                "https://www.googleapis.com/oauth2/v2/userinfo",
                headers={"Authorization": f"Bearer {access_token}"},
            )
            profile_resp.raise_for_status()
            profile_json = profile_resp.json()

        user = await auth_service.validate_google_user(
            db,
            {
                "googleId": profile_json["id"],
                "email": profile_json["email"],
                "firstName": profile_json.get("given_name", ""),
                "lastName": profile_json.get("family_name", ""),
                "picture": profile_json.get("picture"),
            },
        )
        login_res = await auth_service.login_user_from_oauth(db, user)
        query = urlencode(
            {
                "accessToken": login_res["accessToken"],
                "refreshToken": login_res["refreshToken"],
            }
        )
        return RedirectResponse(url=f"{settings.frontend_url}/auth/callback?{query}")
    except Exception:
        return RedirectResponse(url=f"{settings.frontend_url}/login?error=auth_failed")

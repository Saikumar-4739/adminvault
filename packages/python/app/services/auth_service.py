"""AuthUsers business logic mirroring NestJS AuthUsersService."""

from __future__ import annotations

import secrets
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import delete, desc, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.enums import AccessRequestStatus, UserRoleEnum
from app.core.responses import AppError, global_response
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_refresh_token,
    hash_password,
    verify_password_hash,
)
from app.models.auth import AccessRequest, AuthToken, AuthUser
from app.models.employee import Employee
from app.models.enterprise import TenantSetting
from app.schemas.auth import (
    DeleteUserSchema,
    ForgotPasswordSchema,
    LoginUserSchema,
    LogoutUserSchema,
    RefreshTokenSchema,
    RegisterUserSchema,
    RequestAccessSchema,
    ResetPasswordSchema,
    UpdateUserSchema,
)
from app.services.audit_service import record_audit
from app.services.email_service import EmailService
from app.services.role_menus_service import (
    build_default_menus_for_role as get_menus_for_role,
    get_effective_menus_for_role,
)


def _utcnow_naive() -> datetime:
    return datetime.now(UTC).replace(tzinfo=None)


def _user_info_dict(user: AuthUser) -> dict[str, Any]:
    return {
        "id": user.id,
        "fullName": user.full_name,
        "companyId": user.company_id,
        "email": user.email,
        "phNumber": user.ph_number,
        "role": user.user_role,
    }


class AuthService:
    """Service layer for authentication, users, and access requests."""

    def __init__(self, email_service: EmailService | None = None) -> None:
        self.email_service = email_service or EmailService()

    async def register_user(self, db: AsyncSession, req: RegisterUserSchema) -> dict[str, Any]:
        existing = await db.scalar(select(AuthUser).where(AuthUser.email == req.email))
        if existing:
            raise AppError(0, "Email already exists")

        if not req.companyId:
            raise AppError(0, "Invalid company ID")

        emp_id_row = await db.scalar(
            select(Employee.id)
            .where(
                Employee.email == req.email,
                Employee.company_id == req.companyId,
                Employee.deleted_at.is_(None),
            )
            .limit(1)
        )
        employee_id = str(emp_id_row) if emp_id_row is not None else None

        new_user = AuthUser(
            email=req.email,
            full_name=req.fullName,
            ph_number=req.phNumber,
            company_id=req.companyId,
            password_hash=hash_password(req.password),
            user_role=req.role.value if req.role else UserRoleEnum.USER.value,
            status=True,
            employee_id=employee_id,
            password_changed_at=_utcnow_naive(),
        )
        db.add(new_user)
        await db.execute(
            update(AccessRequest)
            .where(AccessRequest.email == req.email)
            .values(status=AccessRequestStatus.COMPLETED.value)
        )
        await db.commit()
        await db.refresh(new_user)
        await record_audit(
            db,
            action="REGISTER_USER",
            module="auth-users",
            company_id=new_user.company_id,
            user_id=new_user.id,
            user_email=new_user.email,
            user_name=new_user.full_name,
            entity_type="auth_users",
            entity_id=new_user.id,
            details={"role": new_user.user_role},
        )
        return global_response(True, 0, "User Created Successfully")

    async def _issue_tokens(self, db: AsyncSession, user: AuthUser) -> tuple[str, str]:
        payload = {
            "username": user.email,
            "email": user.email,
            "sub": user.id,
            "companyId": user.company_id,
            "role": user.user_role,
        }
        access_token = create_access_token(payload)
        refresh_token = create_refresh_token(payload)

        token_row = AuthToken(
            user_id=user.id,
            token=refresh_token,
            expires_at=_utcnow_naive() + timedelta(days=7),
            is_revoked=False,
        )
        db.add(token_row)
        return access_token, refresh_token

    async def login_user(self, db: AsyncSession, req: LoginUserSchema) -> dict[str, Any]:
        user = await db.scalar(select(AuthUser).where(AuthUser.email == req.email))
        if not user:
            raise AppError(401, "Invalid credentials", status_code=401)

        if user.status is False:
            raise AppError(
                401,
                "Account is suspended. Please contact your administrator.",
                status_code=401,
            )

        tenant = await db.scalar(
            select(TenantSetting).where(TenantSetting.company_id == user.company_id)
        )
        if tenant and tenant.status == "suspended":
            raise AppError(
                401,
                "Organization workspace is currently suspended.",
                status_code=401,
            )

        if not verify_password_hash(req.password, user.password_hash):
            raise AppError(401, "Invalid credentials", status_code=401)

        access_token, refresh_token = await self._issue_tokens(db, user)
        await db.commit()

        menus = await get_effective_menus_for_role(db, user.user_role)
        await record_audit(
            db,
            action="LOGIN_USER",
            module="auth-users",
            company_id=user.company_id,
            user_id=user.id,
            user_email=user.email,
            user_name=user.full_name,
            entity_type="auth_users",
            entity_id=user.id,
            details={"role": user.user_role},
        )

        return {
            "status": True,
            "code": 0,
            "message": "User Logged In Successfully",
            "userInfo": _user_info_dict(user),
            "accessToken": access_token,
            "refreshToken": refresh_token,
            "menus": menus,
        }

    async def refresh_token(self, db: AsyncSession, req: RefreshTokenSchema) -> dict[str, Any]:
        try:
            decoded = decode_refresh_token(req.refreshToken)
        except Exception as exc:
            raise AppError(401, "Invalid or expired refresh token", status_code=401) from exc

        token_record = await db.scalar(
            select(AuthToken).where(
                AuthToken.token == req.refreshToken,
                AuthToken.is_revoked.is_(False),
            )
        )
        if not token_record:
            raise AppError(401, "Token has been revoked or is invalid", status_code=401)

        user = await db.scalar(select(AuthUser).where(AuthUser.id == int(decoded["sub"])))
        if not user or user.status is False:
            raise AppError(401, "User no longer active", status_code=401)

        token_record.is_revoked = True
        new_access_token, new_refresh_token = await self._issue_tokens(db, user)
        await db.commit()

        return {
            "status": True,
            "code": 0,
            "message": "Token Refreshed Successfully",
            "userInfo": _user_info_dict(user),
            "accessToken": new_access_token,
            "refreshToken": new_refresh_token,
        }

    async def verify_password(self, db: AsyncSession, user_id: int, password: str) -> bool:
        user = await db.scalar(select(AuthUser).where(AuthUser.id == user_id))
        if not user:
            raise AppError(0, "User not found")
        return verify_password_hash(password, user.password_hash)

    async def request_access(self, db: AsyncSession, req: RequestAccessSchema) -> dict[str, Any]:
        emp_id = await db.scalar(
            select(Employee.id)
            .where(Employee.email == req.email, Employee.deleted_at.is_(None))
            .limit(1)
        )
        if emp_id is None:
            raise AppError(
                0,
                "Your email is not registered in our employee directory. Please contact HR.",
            )

        existing_user = await db.scalar(select(AuthUser).where(AuthUser.email == req.email))
        if existing_user:
            raise AppError(
                0,
                "A login account already exists for this email. Please try logging in.",
            )

        pending = await db.scalar(
            select(AccessRequest).where(
                AccessRequest.email == req.email,
                AccessRequest.status == AccessRequestStatus.PENDING.value,
            )
        )
        if pending:
            raise AppError(
                0,
                "An access request for this email has already been raised and is pending review.",
            )

        entity = AccessRequest(
            name=req.name,
            email=req.email,
            description=req.description,
            status=AccessRequestStatus.PENDING.value,
        )
        db.add(entity)
        await db.commit()

        await self.email_service.send_access_request_email(req.name, req.email)
        return global_response(True, 0, "Access request sent successfully")

    async def get_access_requests(self, db: AsyncSession) -> dict[str, Any]:
        result = await db.execute(select(AccessRequest).order_by(desc(AccessRequest.createdAt)))
        requests = result.scalars().all()
        formatted = [
            {
                "id": r.id,
                "name": r.name,
                "email": r.email,
                "description": r.description,
                "status": r.status,
                "createdAt": r.createdAt,
            }
            for r in requests
        ]
        return {
            "status": True,
            "code": 0,
            "message": "Access requests retrieved",
            "requests": formatted,
        }

    async def close_access_request(self, db: AsyncSession, request_id: int) -> dict[str, Any]:
        entity = await db.scalar(select(AccessRequest).where(AccessRequest.id == request_id))
        if not entity:
            raise AppError(0, "Access request not found")
        entity.status = AccessRequestStatus.COMPLETED.value
        await db.commit()
        return global_response(True, 0, "Access request closed")

    async def delete_access_request(self, db: AsyncSession, request_id: int) -> dict[str, Any]:
        entity = await db.scalar(select(AccessRequest).where(AccessRequest.id == request_id))
        if not entity:
            raise AppError(0, "Access request not found")
        await db.execute(delete(AccessRequest).where(AccessRequest.id == request_id))
        await db.commit()
        return global_response(True, 0, "Access request deleted successfully")

    async def logout_user(self, db: AsyncSession, req: LogoutUserSchema) -> dict[str, Any]:
        user = await db.scalar(select(AuthUser).where(AuthUser.email == req.email))
        if not user:
            raise AppError(0, "Email does not exist")

        await db.execute(
            update(AuthToken).where(AuthToken.user_id == user.id).values(is_revoked=True)
        )
        user.last_login = _utcnow_naive()
        await db.commit()
        await record_audit(
            db,
            action="LOGOUT_USER",
            module="auth-users",
            company_id=user.company_id,
            user_id=user.id,
            user_email=user.email,
            user_name=user.full_name,
            entity_type="auth_users",
            entity_id=user.id,
        )
        return global_response(True, 0, "User Logged Out Successfully")

    async def update_user(self, db: AsyncSession, req: UpdateUserSchema) -> dict[str, Any]:
        existing_user: AuthUser | None = None
        if req.id is not None:
            existing_user = await db.scalar(select(AuthUser).where(AuthUser.id == req.id))
        elif req.email is not None:
            existing_user = await db.scalar(select(AuthUser).where(AuthUser.email == req.email))
        elif req.companyId is not None:
            # Preserves legacy fallback if caller sent id in companyId
            existing_user = await db.scalar(select(AuthUser).where(AuthUser.id == req.companyId))

        if not existing_user:
            raise AppError(0, "User does not exist")

        if req.fullName:
            existing_user.full_name = req.fullName
        if req.phNumber:
            existing_user.ph_number = req.phNumber
        if req.role:
            existing_user.user_role = req.role.value
        if req.companyId is not None:
            existing_user.company_id = req.companyId
        if req.password:
            existing_user.password_hash = hash_password(req.password)
            existing_user.password_changed_at = _utcnow_naive()

        await db.commit()
        return global_response(True, 0, "User Updated Successfully")

    async def delete_user(self, db: AsyncSession, req: DeleteUserSchema) -> dict[str, Any]:
        existing_user = await db.scalar(select(AuthUser).where(AuthUser.email == req.email))
        if not existing_user:
            raise AppError(0, "Email does not exist")

        await db.execute(delete(AuthUser).where(AuthUser.email == req.email))
        await db.commit()
        return global_response(True, 0, "User Deleted Successfully")

    async def get_all_users(self, db: AsyncSession, company_id: int) -> dict[str, Any]:
        result = await db.execute(select(AuthUser).where(AuthUser.company_id == company_id))
        users = result.scalars().all()
        if not users:
            raise AppError(0, "No users found")

        formatted = [
            {
                "id": u.id,
                "fullName": u.full_name,
                "email": u.email,
                "phNumber": u.ph_number,
                "companyId": u.company_id,
                "userRole": u.user_role,
                "status": bool(u.status),
                "lastLogin": u.last_login,
                "roles": u.user_role,
                "createdAt": u.created_at,
                "updatedAt": u.updated_at,
            }
            for u in users
        ]
        return {
            "status": True,
            "code": 0,
            "message": "Users Retrieved Successfully",
            "users": formatted,
        }

    async def forgot_password(self, db: AsyncSession, req: ForgotPasswordSchema) -> dict[str, Any]:
        user = await db.scalar(select(AuthUser).where(AuthUser.email == req.email))
        if not user:
            return global_response(
                True,
                200,
                "If an account exists with this email, a reset instructions have been sent.",
            )

        token = secrets.token_hex(32)
        user.reset_token = token
        user.reset_token_expiry = _utcnow_naive() + timedelta(hours=1)
        await db.commit()

        sent = await self.email_service.send_password_reset_email(user.email, token)
        if not sent:
            raise AppError(0, "Failed to send password reset email. Please try again later.")

        return global_response(True, 200, "Password reset instructions sent.")

    async def reset_password(self, db: AsyncSession, req: ResetPasswordSchema) -> dict[str, Any]:
        user = await db.scalar(select(AuthUser).where(AuthUser.email == req.email))
        if not user:
            raise AppError(400, "User email not found.")

        user.password_hash = hash_password(req.newPassword)
        user.reset_token = None
        user.reset_token_expiry = None
        user.password_changed_at = _utcnow_naive()
        await db.commit()
        return global_response(True, 200, "Password has been reset successfully.")

    async def validate_google_user(self, db: AsyncSession, profile: dict[str, Any]) -> AuthUser:
        google_id = profile["googleId"]
        email = profile["email"]
        first_name = profile.get("firstName", "")
        last_name = profile.get("lastName", "")
        picture = profile.get("picture")

        user = await db.scalar(
            select(AuthUser).where(or_(AuthUser.google_id == google_id, AuthUser.email == email))
        )
        if not user:
            user = AuthUser(
                email=email,
                full_name=f"{first_name} {last_name}".strip() or email,
                company_id=1,
                google_id=google_id,
                picture=picture,
                status=True,
                user_role=UserRoleEnum.USER.value,
                employee_id=f"EMP-G-{int(datetime.now(UTC).timestamp() * 1000)}",
            )
            db.add(user)
            await db.commit()
            await db.refresh(user)
        else:
            changed = False
            if not user.google_id:
                user.google_id = google_id
                changed = True
            if picture and not user.picture:
                user.picture = picture
                changed = True
            if changed:
                await db.commit()

        return user

    async def login_user_from_oauth(self, db: AsyncSession, user: AuthUser) -> dict[str, Any]:
        access_token, refresh_token = await self._issue_tokens(db, user)
        await db.commit()
        menus = await get_effective_menus_for_role(db, user.user_role)
        return {
            "status": True,
            "code": 0,
            "message": "User Logged In via OAuth Successfully",
            "userInfo": _user_info_dict(user),
            "accessToken": access_token,
            "refreshToken": refresh_token,
            "menus": menus,
        }

    async def get_me(self, db: AsyncSession, user_id: int) -> dict[str, Any]:
        user = await db.scalar(select(AuthUser).where(AuthUser.id == user_id))
        if not user:
            raise AppError(404, "User not found", status_code=404)

        menus = await get_effective_menus_for_role(db, user.user_role)
        return {
            "status": True,
            "code": 0,
            "message": "Profile retrieved successfully",
            "userInfo": _user_info_dict(user),
            "menus": menus,
        }

"""IAM service: user suspension, force logout, session management, and RFC 6238 TOTP MFA."""

from __future__ import annotations

import base64
import hashlib
import hmac
import secrets
import struct
import time
from datetime import UTC, datetime
from typing import Any
from urllib.parse import quote

from sqlalchemy import desc, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.responses import AppError, global_response
from app.core.security import AuthenticatedUser
from app.models.auth import AuthToken, AuthUser
from app.models.enterprise import UserMfaConfig
from app.services.audit_service import record_audit


def _totp_code(secret_b32: str, counter: int) -> str:
    padded = secret_b32.upper() + "=" * ((8 - len(secret_b32) % 8) % 8)
    key = base64.b32decode(padded, casefold=True)
    msg = struct.pack(">Q", counter)
    digest = hmac.new(key, msg, hashlib.sha1).digest()
    offset = digest[-1] & 0x0F
    code_int = (struct.unpack(">I", digest[offset : offset + 4])[0] & 0x7FFFFFFF) % 1_000_000
    return f"{code_int:06d}"


def verify_totp(secret_b32: str, code: str, window: int = 1) -> bool:
    clean = code.strip().replace(" ", "")
    if not clean.isdigit() or len(clean) != 6:
        return False
    now_step = int(time.time() // 30)
    for delta in range(-window, window + 1):
        if hmac.compare_digest(_totp_code(secret_b32, now_step + delta), clean):
            return True
    return False


class IamService:
    """Service layer for user lifecycle controls, sessions, and TOTP MFA."""

    async def set_user_status(
        self,
        db: AsyncSession,
        user_id: int,
        is_active: bool,
        actor: AuthenticatedUser,
    ) -> dict[str, Any]:
        user = await db.scalar(select(AuthUser).where(AuthUser.id == user_id))
        if not user:
            raise AppError(0, "User not found")
        if user.id == actor.userId and not is_active:
            raise AppError(0, "You cannot suspend your own account")

        user.status = is_active
        if not is_active:
            await db.execute(
                update(AuthToken)
                .where(AuthToken.user_id == user_id)
                .values(is_revoked=True)
            )
        await db.commit()

        await record_audit(
            db,
            action="ACTIVATE_USER" if is_active else "SUSPEND_USER",
            module="iam",
            company_id=actor.companyId,
            user_id=actor.userId,
            user_email=actor.email,
            entity_type="auth_users",
            entity_id=user.id,
            details={"targetEmail": user.email, "status": is_active},
        )
        return global_response(
            True,
            0,
            f"User {'activated' if is_active else 'suspended'} successfully",
            {"id": user.id, "status": bool(user.status)},
        )

    async def force_logout_user(
        self, db: AsyncSession, user_id: int, actor: AuthenticatedUser
    ) -> dict[str, Any]:
        user = await db.scalar(select(AuthUser).where(AuthUser.id == user_id))
        if not user:
            raise AppError(0, "User not found")

        await db.execute(
            update(AuthToken)
            .where(AuthToken.user_id == user_id)
            .values(is_revoked=True)
        )
        await db.commit()

        await record_audit(
            db,
            action="FORCE_LOGOUT_USER",
            module="iam",
            company_id=actor.companyId,
            user_id=actor.userId,
            user_email=actor.email,
            entity_type="auth_users",
            entity_id=user.id,
            details={"targetEmail": user.email},
        )
        return global_response(
            True, 0, f"All active sessions revoked for {user.email}"
        )

    async def list_sessions(
        self, db: AsyncSession, *, company_id: int | None
    ) -> dict[str, Any]:
        now = datetime.now(UTC).replace(tzinfo=None)
        tokens = (
            await db.execute(
                select(AuthToken)
                .where(AuthToken.is_revoked.is_(False), AuthToken.expires_at > now)
                .order_by(desc(AuthToken.id))
                .limit(100)
            )
        ).scalars().all()

        user_ids = {t.user_id for t in tokens}
        users_by_id: dict[int, AuthUser] = {}
        if user_ids:
            u_stmt = select(AuthUser).where(AuthUser.id.in_(user_ids))
            if company_id:
                u_stmt = u_stmt.where(AuthUser.company_id == company_id)
            users = (await db.execute(u_stmt)).scalars().all()
            users_by_id = {u.id: u for u in users}

        items = []
        for tok in tokens:
            u = users_by_id.get(tok.user_id)
            if not u:
                continue
            items.append(
                {
                    "id": tok.id,
                    "userId": tok.user_id,
                    "userEmail": u.email,
                    "userName": u.full_name,
                    "userRole": u.user_role,
                    "createdAt": tok.created_at.isoformat() if tok.created_at else None,
                    "expiresAt": tok.expires_at.isoformat() if tok.expires_at else None,
                }
            )
        return global_response(True, 0, "Active sessions retrieved", items)

    async def revoke_session(
        self, db: AsyncSession, token_id: int, actor: AuthenticatedUser
    ) -> dict[str, Any]:
        tok = await db.scalar(select(AuthToken).where(AuthToken.id == token_id))
        if not tok:
            raise AppError(0, "Session not found")
        tok.is_revoked = True
        await db.commit()

        await record_audit(
            db,
            action="REVOKE_SESSION",
            module="iam",
            company_id=actor.companyId,
            user_id=actor.userId,
            user_email=actor.email,
            entity_type="auth_tokens",
            entity_id=token_id,
        )
        return global_response(True, 0, "Session revoked")

    async def get_mfa_status(self, db: AsyncSession, user_id: int) -> dict[str, Any]:
        cfg = await db.scalar(
            select(UserMfaConfig).where(UserMfaConfig.user_id == user_id)
        )
        return global_response(
            True,
            0,
            "MFA status retrieved",
            {
                "isEnabled": bool(cfg.is_enabled) if cfg else False,
                "hasSecret": cfg is not None,
                "backupCodesCount": len(cfg.backup_codes or []) if cfg else 0,
            },
        )

    async def setup_mfa(
        self, db: AsyncSession, actor: AuthenticatedUser
    ) -> dict[str, Any]:
        raw_bytes = secrets.token_bytes(20)
        secret = base64.b32encode(raw_bytes).decode("ascii").rstrip("=")
        backup_codes = [secrets.token_hex(4).upper() for _ in range(6)]

        cfg = await db.scalar(
            select(UserMfaConfig).where(UserMfaConfig.user_id == actor.userId)
        )
        if cfg:
            cfg.secret = secret
            cfg.is_enabled = False
            cfg.backup_codes = backup_codes
        else:
            db.add(
                UserMfaConfig(
                    user_id=actor.userId,
                    secret=secret,
                    is_enabled=False,
                    backup_codes=backup_codes,
                )
            )
        await db.commit()

        otpauth_uri = (
            f"otpauth://totp/{quote('Admin Vault')}:{quote(actor.email)}"
            f"?secret={secret}&issuer={quote('Admin Vault')}&algorithm=SHA1&digits=6&period=30"
        )
        return global_response(
            True,
            0,
            "MFA secret generated. Verify code to enable.",
            {
                "secret": secret,
                "otpauthUri": otpauth_uri,
                "backupCodes": backup_codes,
            },
        )

    async def verify_and_enable_mfa(
        self, db: AsyncSession, code: str, actor: AuthenticatedUser
    ) -> dict[str, Any]:
        cfg = await db.scalar(
            select(UserMfaConfig).where(UserMfaConfig.user_id == actor.userId)
        )
        if not cfg:
            raise AppError(0, "MFA setup not initiated")

        if not verify_totp(cfg.secret, code):
            raise AppError(0, "Invalid 6-digit authenticator code")

        cfg.is_enabled = True
        await db.commit()

        await record_audit(
            db,
            action="ENABLE_MFA",
            module="iam",
            company_id=actor.companyId,
            user_id=actor.userId,
            user_email=actor.email,
            entity_type="user_mfa_configs",
            entity_id=cfg.id,
        )
        return global_response(True, 0, "Two-factor authentication enabled")

    async def disable_mfa(
        self, db: AsyncSession, actor: AuthenticatedUser
    ) -> dict[str, Any]:
        cfg = await db.scalar(
            select(UserMfaConfig).where(UserMfaConfig.user_id == actor.userId)
        )
        if cfg:
            cfg.is_enabled = False
            await db.commit()

        await record_audit(
            db,
            action="DISABLE_MFA",
            module="iam",
            company_id=actor.companyId,
            user_id=actor.userId,
            user_email=actor.email,
        )
        return global_response(True, 0, "Two-factor authentication disabled")

"""Integrations service: Public API keys and outbound signed webhooks."""

from __future__ import annotations

import hashlib
import hmac
import json
import secrets
from datetime import UTC, datetime, timedelta
from typing import Any

import httpx
from sqlalchemy import delete, desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.responses import AppError, global_response
from app.core.security import AuthenticatedUser
from app.models.enterprise import ApiKey, WebhookConfig
from app.schemas.enterprise import ApiKeyCreateSchema, WebhookCreateSchema
from app.services.audit_service import record_audit


class IntegrationsService:
    """Service layer for API keys and webhook endpoints."""

    async def list_api_keys(
        self, db: AsyncSession, company_id: int
    ) -> dict[str, Any]:
        rows = (
            await db.execute(
                select(ApiKey)
                .where(ApiKey.company_id == company_id)
                .order_by(desc(ApiKey.id))
            )
        ).scalars().all()
        items = [
            {
                "id": k.id,
                "name": k.name,
                "keyPrefix": k.key_prefix,
                "scopes": k.scopes or [],
                "isActive": bool(k.is_active),
                "createdBy": k.created_by,
                "expiresAt": k.expires_at.isoformat() if k.expires_at else None,
                "createdAt": k.created_at.isoformat() if k.created_at else None,
            }
            for k in rows
        ]
        return global_response(True, 0, "API keys retrieved", items)

    async def create_api_key(
        self,
        db: AsyncSession,
        req: ApiKeyCreateSchema,
        actor: AuthenticatedUser,
    ) -> dict[str, Any]:
        company_id = actor.companyId or 1
        raw_secret = f"av_live_{secrets.token_urlsafe(24)}"
        key_hash = hashlib.sha256(raw_secret.encode("utf-8")).hexdigest()
        key_prefix = raw_secret[:14]
        expires_at = (
            datetime.now(UTC).replace(tzinfo=None) + timedelta(days=req.expiresInDays)
            if req.expiresInDays
            else None
        )

        row = ApiKey(
            company_id=company_id,
            name=req.name.strip(),
            key_prefix=key_prefix,
            key_hash=key_hash,
            scopes=req.scopes,
            is_active=True,
            expires_at=expires_at,
            created_by=actor.email,
        )
        db.add(row)
        await db.commit()
        await db.refresh(row)

        await record_audit(
            db,
            action="CREATE_API_KEY",
            module="integrations",
            company_id=company_id,
            user_id=actor.userId,
            user_email=actor.email,
            entity_type="api_keys",
            entity_id=row.id,
            details={"name": row.name, "scopes": row.scopes},
        )
        return global_response(
            True,
            0,
            "API key created (copy secret now; it will not be shown again)",
            {
                "id": row.id,
                "name": row.name,
                "keyPrefix": row.key_prefix,
                "plainKey": raw_secret,
                "scopes": row.scopes or [],
                "expiresAt": row.expires_at.isoformat() if row.expires_at else None,
            },
        )

    async def delete_api_key(
        self, db: AsyncSession, key_id: int, actor: AuthenticatedUser
    ) -> dict[str, Any]:
        row = await db.scalar(select(ApiKey).where(ApiKey.id == key_id))
        if not row:
            raise AppError(0, "API key not found")
        await db.execute(delete(ApiKey).where(ApiKey.id == key_id))
        await db.commit()

        await record_audit(
            db,
            action="REVOKE_API_KEY",
            module="integrations",
            company_id=actor.companyId,
            user_id=actor.userId,
            user_email=actor.email,
            entity_type="api_keys",
            entity_id=key_id,
        )
        return global_response(True, 0, "API key revoked")

    async def list_webhooks(
        self, db: AsyncSession, company_id: int
    ) -> dict[str, Any]:
        rows = (
            await db.execute(
                select(WebhookConfig)
                .where(WebhookConfig.company_id == company_id)
                .order_by(desc(WebhookConfig.id))
            )
        ).scalars().all()
        items = [
            {
                "id": w.id,
                "name": w.name,
                "url": w.url,
                "events": w.events or [],
                "isActive": bool(w.is_active),
                "lastStatus": w.last_status,
                "lastTriggeredAt": (
                    w.last_triggered_at.isoformat() if w.last_triggered_at else None
                ),
            }
            for w in rows
        ]
        return global_response(True, 0, "Webhooks retrieved", items)

    async def create_webhook(
        self,
        db: AsyncSession,
        req: WebhookCreateSchema,
        actor: AuthenticatedUser,
    ) -> dict[str, Any]:
        company_id = actor.companyId or 1
        secret = f"whsec_{secrets.token_hex(16)}"
        row = WebhookConfig(
            company_id=company_id,
            name=req.name.strip(),
            url=req.url.strip(),
            secret=secret,
            events=req.events,
            is_active=req.isActive,
        )
        db.add(row)
        await db.commit()
        await db.refresh(row)

        await record_audit(
            db,
            action="CREATE_WEBHOOK",
            module="integrations",
            company_id=company_id,
            user_id=actor.userId,
            user_email=actor.email,
            entity_type="webhook_configs",
            entity_id=row.id,
            details={"name": row.name, "url": row.url},
        )
        return global_response(
            True,
            0,
            "Webhook created",
            {
                "id": row.id,
                "name": row.name,
                "url": row.url,
                "secret": secret,
                "events": row.events or [],
            },
        )

    async def test_webhook(
        self, db: AsyncSession, webhook_id: int, actor: AuthenticatedUser
    ) -> dict[str, Any]:
        row = await db.scalar(
            select(WebhookConfig).where(WebhookConfig.id == webhook_id)
        )
        if not row:
            raise AppError(0, "Webhook not found")

        payload = {
            "event": "webhook.test",
            "companyId": row.company_id,
            "triggeredBy": actor.email,
            "timestamp": datetime.now(UTC).isoformat(),
        }
        body_bytes = json.dumps(payload).encode("utf-8")
        signature = hmac.new(
            row.secret.encode("utf-8"), body_bytes, hashlib.sha256
        ).hexdigest()

        status_text = "200 OK"
        try:
            async with httpx.AsyncClient(timeout=5) as client:
                resp = await client.post(
                    row.url,
                    content=body_bytes,
                    headers={
                        "Content-Type": "application/json",
                        "X-AdminVault-Signature": f"sha256={signature}",
                    },
                )
                status_text = f"{resp.status_code}"
        except Exception as exc:
            status_text = f"delivery_failed: {type(exc).__name__}"

        row.last_status = status_text
        row.last_triggered_at = datetime.now(UTC).replace(tzinfo=None)
        await db.commit()
        return global_response(
            True,
            0,
            f"Webhook test completed ({status_text})",
            {"id": row.id, "lastStatus": status_text},
        )

    async def delete_webhook(
        self, db: AsyncSession, webhook_id: int, actor: AuthenticatedUser
    ) -> dict[str, Any]:
        row = await db.scalar(
            select(WebhookConfig).where(WebhookConfig.id == webhook_id)
        )
        if not row:
            raise AppError(0, "Webhook not found")
        await db.execute(delete(WebhookConfig).where(WebhookConfig.id == webhook_id))
        await db.commit()

        await record_audit(
            db,
            action="DELETE_WEBHOOK",
            module="integrations",
            company_id=actor.companyId,
            user_id=actor.userId,
            user_email=actor.email,
            entity_type="webhook_configs",
            entity_id=webhook_id,
        )
        return global_response(True, 0, "Webhook deleted")

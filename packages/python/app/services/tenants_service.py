"""Multi-tenant settings, cross-tenant overview, and compliance posture service."""

from __future__ import annotations

from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.responses import global_response
from app.core.security import AuthenticatedUser
from app.models.asset import AssetInfo
from app.models.auth import AuthUser
from app.models.company import CompanyInfo
from app.models.dynamic import AuditLog
from app.models.enterprise import TenantSetting, UserMfaConfig
from app.schemas.enterprise import TenantSettingsUpdateSchema
from app.services.audit_service import record_audit

DEFAULT_FEATURE_FLAGS = {
    "sso": True,
    "mfa": True,
    "customFields": True,
    "automation": True,
    "aiTriage": True,
    "esgTracking": True,
    "webhooks": True,
}


def _settings_to_dict(s: TenantSetting) -> dict[str, Any]:
    return {
        "id": s.id,
        "companyId": s.company_id,
        "status": s.status,
        "domain": s.domain,
        "timezone": s.timezone,
        "language": s.language,
        "currency": s.currency,
        "primaryColor": s.primary_color,
        "logoUrl": s.logo_url,
        "passwordMinLength": s.password_min_length,
        "requireMfa": bool(s.require_mfa),
        "sessionTimeoutMinutes": s.session_timeout_minutes,
        "retentionDays": s.retention_days,
        "featureFlags": s.feature_flags or DEFAULT_FEATURE_FLAGS,
        "updatedAt": s.updated_at.isoformat() if s.updated_at else None,
    }


class TenantsService:
    """Service layer for multi-tenant policies, branding, and compliance reports."""

    async def get_or_create_settings(
        self, db: AsyncSession, company_id: int
    ) -> TenantSetting:
        setting = await db.scalar(
            select(TenantSetting).where(TenantSetting.company_id == company_id)
        )
        if not setting:
            setting = TenantSetting(
                company_id=company_id,
                status="active",
                timezone="UTC",
                language="en",
                currency="USD",
                primary_color="#4f46e5",
                password_min_length=8,
                require_mfa=False,
                session_timeout_minutes=480,
                retention_days=365,
                feature_flags=dict(DEFAULT_FEATURE_FLAGS),
            )
            db.add(setting)
            await db.commit()
            await db.refresh(setting)
        return setting

    async def get_settings(self, db: AsyncSession, company_id: int) -> dict[str, Any]:
        setting = await self.get_or_create_settings(db, company_id)
        return global_response(
            True, 0, "Tenant settings retrieved", _settings_to_dict(setting)
        )

    async def update_settings(
        self,
        db: AsyncSession,
        req: TenantSettingsUpdateSchema,
        actor: AuthenticatedUser,
    ) -> dict[str, Any]:
        company_id = req.companyId or actor.companyId or 1
        setting = await self.get_or_create_settings(db, company_id)

        if req.status is not None:
            setting.status = req.status
        if req.domain is not None:
            setting.domain = req.domain
        if req.timezone is not None:
            setting.timezone = req.timezone
        if req.language is not None:
            setting.language = req.language
        if req.currency is not None:
            setting.currency = req.currency
        if req.primaryColor is not None:
            setting.primary_color = req.primaryColor
        if req.logoUrl is not None:
            setting.logo_url = req.logoUrl
        if req.passwordMinLength is not None:
            setting.password_min_length = req.passwordMinLength
        if req.requireMfa is not None:
            setting.require_mfa = req.requireMfa
        if req.sessionTimeoutMinutes is not None:
            setting.session_timeout_minutes = req.sessionTimeoutMinutes
        if req.retentionDays is not None:
            setting.retention_days = req.retentionDays
        if req.featureFlags is not None:
            setting.feature_flags = req.featureFlags

        await db.commit()
        await db.refresh(setting)

        await record_audit(
            db,
            action="UPDATE_TENANT_SETTINGS",
            module="tenants",
            company_id=company_id,
            user_id=actor.userId,
            user_email=actor.email,
            entity_type="tenant_settings",
            entity_id=setting.id,
            details={"status": setting.status, "requireMfa": setting.require_mfa},
        )
        return global_response(
            True, 0, "Tenant settings saved", _settings_to_dict(setting)
        )

    async def get_cross_tenant_overview(self, db: AsyncSession) -> dict[str, Any]:
        companies = (await db.execute(select(CompanyInfo))).scalars().all()
        settings = (await db.execute(select(TenantSetting))).scalars().all()
        settings_by_cid = {s.company_id: s for s in settings}

        user_counts = dict(
            (
                await db.execute(
                    select(AuthUser.company_id, func.count()).group_by(AuthUser.company_id)
                )
            ).all()
        )
        asset_counts = dict(
            (
                await db.execute(
                    select(AssetInfo.company_id, func.count())
                    .where(AssetInfo.deleted_at.is_(None))
                    .group_by(AssetInfo.company_id)
                )
            ).all()
        )

        overview = []
        for comp in companies:
            st = settings_by_cid.get(comp.id)
            u_cnt = int(user_counts.get(comp.id, 0))
            a_cnt = int(asset_counts.get(comp.id, 0))
            score = 70
            if st and st.require_mfa:
                score += 15
            if st and st.retention_days >= 365:
                score += 10
            if u_cnt > 0:
                score += 5
            overview.append(
                {
                    "companyId": comp.id,
                    "companyName": comp.company_name,
                    "location": comp.location,
                    "status": st.status if st else "active",
                    "timezone": st.timezone if st else "UTC",
                    "requireMfa": bool(st.require_mfa) if st else False,
                    "usersCount": u_cnt,
                    "assetsCount": a_cnt,
                    "healthScore": min(100, score),
                }
            )
        return global_response(True, 0, "Cross-tenant overview retrieved", overview)

    async def get_compliance_report(
        self, db: AsyncSession, company_id: int
    ) -> dict[str, Any]:
        setting = await self.get_or_create_settings(db, company_id)

        total_users = int(
            await db.scalar(
                select(func.count())
                .select_from(AuthUser)
                .where(AuthUser.company_id == company_id)
            )
            or 0
        )
        mfa_enabled = int(
            await db.scalar(
                select(func.count())
                .select_from(UserMfaConfig)
                .where(UserMfaConfig.is_enabled.is_(True))
            )
            or 0
        )
        total_assets = int(
            await db.scalar(
                select(func.count())
                .select_from(AssetInfo)
                .where(AssetInfo.company_id == company_id, AssetInfo.deleted_at.is_(None))
            )
            or 0
        )
        encrypted_assets = int(
            await db.scalar(
                select(func.count())
                .select_from(AssetInfo)
                .where(
                    AssetInfo.company_id == company_id,
                    AssetInfo.deleted_at.is_(None),
                    AssetInfo.encryption_status == "encrypted",
                )
            )
            or 0
        )
        compliant_assets = int(
            await db.scalar(
                select(func.count())
                .select_from(AssetInfo)
                .where(
                    AssetInfo.company_id == company_id,
                    AssetInfo.deleted_at.is_(None),
                    AssetInfo.compliance_status == "compliant",
                )
            )
            or 0
        )
        audit_count = int(
            await db.scalar(select(func.count()).select_from(AuditLog)) or 0
        )

        mfa_rate = round((mfa_enabled / total_users) * 100, 1) if total_users else 0.0
        encryption_rate = (
            round((encrypted_assets / total_assets) * 100, 1) if total_assets else 100.0
        )
        compliance_rate = (
            round((compliant_assets / total_assets) * 100, 1) if total_assets else 100.0
        )

        controls = [
            {
                "framework": "SOC 2",
                "control": "Immutable Admin Audit Logging",
                "status": "passing" if audit_count > 0 else "warning",
                "metric": f"{audit_count} events recorded",
            },
            {
                "framework": "ISO 27001",
                "control": "Multi-Factor Authentication (MFA)",
                "status": "passing" if mfa_rate >= 50 or setting.require_mfa else "attention",
                "metric": f"{mfa_rate}% adoption ({mfa_enabled}/{total_users} users)",
            },
            {
                "framework": "HIPAA / SOC 2",
                "control": "Endpoint Disk Encryption",
                "status": "passing" if encryption_rate >= 80 else "attention",
                "metric": f"{encryption_rate}% encrypted",
            },
            {
                "framework": "GDPR",
                "control": "Data Retention Policy",
                "status": "passing" if setting.retention_days >= 90 else "warning",
                "metric": f"{setting.retention_days} days retention",
            },
        ]

        return global_response(
            True,
            0,
            "Compliance report generated",
            {
                "companyId": company_id,
                "mfaAdoptionRate": mfa_rate,
                "encryptionRate": encryption_rate,
                "deviceComplianceRate": compliance_rate,
                "auditLogEvents": audit_count,
                "retentionDays": setting.retention_days,
                "controls": controls,
            },
        )

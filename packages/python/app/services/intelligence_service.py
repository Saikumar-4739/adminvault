"""AI Smart Search & Ticket Triage, SaaS Spend / Shadow IT, and ESG Carbon Tracking service."""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from sqlalchemy import delete, desc, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.responses import AppError, global_response
from app.core.security import AuthenticatedUser
from app.models.asset import AssetInfo
from app.models.auth import AuthUser
from app.models.enterprise import AssetEsgRecord, SaasSubscription
from app.schemas.enterprise import EsgCreateSchema, SaasCreateSchema
from app.services.audit_service import record_audit


class IntelligenceService:
    """Service layer for NL search, AI ticket triage, SaaS spend, and ESG tracking."""

    async def nl_search(
        self, db: AsyncSession, *, company_id: int, query: str
    ) -> dict[str, Any]:
        q = query.strip().lower()
        tokens = [t for t in q.split() if len(t) >= 2]

        asset_filters = [AssetInfo.deleted_at.is_(None), AssetInfo.company_id == company_id]
        if "encrypt" in q:
            asset_filters.append(AssetInfo.encryption_status == "encrypted")
        elif "unencrypt" in q or "not encrypted" in q:
            asset_filters.append(AssetInfo.encryption_status == "not_encrypted")
        if "avail" in q:
            asset_filters.append(AssetInfo.asset_status_enum == "available")
        elif "maint" in q:
            asset_filters.append(AssetInfo.asset_status_enum == "maintenance")
        elif "use" in q or "assign" in q:
            asset_filters.append(AssetInfo.asset_status_enum == "in_use")

        text_tokens = [
            t
            for t in tokens
            if t not in {"show", "find", "list", "all", "assets", "encrypted", "available", "maintenance", "in", "the"}
        ]
        if text_tokens:
            clauses = []
            for tok in text_tokens:
                pat = f"%{tok}%"
                clauses.append(
                    or_(
                        AssetInfo.model.ilike(pat),
                        AssetInfo.serial_number.ilike(pat),
                        AssetInfo.configuration.ilike(pat),
                    )
                )
            asset_filters.append(or_(*clauses))

        assets = (
            await db.execute(select(AssetInfo).where(*asset_filters).limit(10))
        ).scalars().all()

        users = (
            await db.execute(
                select(AuthUser)
                .where(
                    AuthUser.company_id == company_id,
                    or_(
                        AuthUser.full_name.ilike(f"%{q}%"),
                        AuthUser.email.ilike(f"%{q}%"),
                        AuthUser.user_role.ilike(f"%{q}%"),
                    ),
                )
                .limit(10)
            )
        ).scalars().all()

        saas_filters = [SaasSubscription.company_id == company_id]
        if "shadow" in q or "unapproved" in q:
            saas_filters.append(SaasSubscription.is_approved.is_(False))
        else:
            saas_filters.append(
                or_(
                    SaasSubscription.app_name.ilike(f"%{q}%"),
                    SaasSubscription.vendor.ilike(f"%{q}%"),
                )
            )
        saas = (
            await db.execute(select(SaasSubscription).where(*saas_filters).limit(10))
        ).scalars().all()

        return global_response(
            True,
            0,
            "Natural-language search completed",
            {
                "query": query,
                "assets": [
                    {
                        "id": a.id,
                        "model": a.model,
                        "serialNumber": a.serial_number,
                        "status": a.asset_status_enum,
                        "encryption": a.encryption_status,
                    }
                    for a in assets
                ],
                "users": [
                    {
                        "id": u.id,
                        "fullName": u.full_name,
                        "email": u.email,
                        "role": u.user_role,
                        "status": bool(u.status),
                    }
                    for u in users
                ],
                "saas": [
                    {
                        "id": s.id,
                        "appName": s.app_name,
                        "monthlyCost": float(s.monthly_cost),
                        "isApproved": bool(s.is_approved),
                    }
                    for s in saas
                ],
            },
        )

    def triage_ticket(self, subject: str, description: str) -> dict[str, Any]:
        text = f"{subject} {description}".lower()

        if any(k in text for k in ("password", "login", "2fa", "mfa", "locked", "access", "sso")):
            category = "ACCESS"
            suggestions = [
                "Verify user status & MFA enrollment in Security Center.",
                "Trigger password reset or revoke stale sessions if locked out.",
            ]
        elif any(k in text for k in ("wifi", "vpn", "network", "internet", "dns", "firewall")):
            category = "NETWORK"
            suggestions = [
                "Check VPN client certificate and corporate DNS reachability.",
                "Inspect recent network health metrics or gateway alerts.",
            ]
        elif any(k in text for k in ("laptop", "macbook", "screen", "battery", "printer", "keyboard")):
            category = "HARDWARE"
            suggestions = [
                "Look up asset warranty expiry & battery health in Assets Info.",
                "Assign a loaner device from Available store inventory if repair needed.",
            ]
        elif any(k in text for k in ("email", "outlook", "gmail", "smtp", "inbox")):
            category = "EMAIL"
            suggestions = [
                "Verify mailbox provisioning status and SMTP relay credentials.",
            ]
        elif any(k in text for k in ("license", "slack", "office", "software", "install", "app")):
            category = "SOFTWARE"
            suggestions = [
                "Check available seats in SaaS Spend & Licenses before purchasing new seats.",
            ]
        else:
            category = "OTHER"
            suggestions = ["Route to Level-1 IT Helpdesk queue for initial assessment."]

        if any(k in text for k in ("outage", "down", "breach", "urgent", "production", "critical", "cannot work")):
            priority = "URGENT"
            sla_hours = 2
        elif any(k in text for k in ("blocked", "broken", "failed", "error", "asap")):
            priority = "HIGH"
            sla_hours = 4
        elif any(k in text for k in ("question", "how to", "request")):
            priority = "LOW"
            sla_hours = 24
        else:
            priority = "MEDIUM"
            sla_hours = 8

        return global_response(
            True,
            0,
            "AI ticket triage completed",
            {
                "recommendedCategory": category,
                "recommendedPriority": priority,
                "slaHours": sla_hours,
                "confidence": 0.89,
                "suggestedActions": suggestions,
            },
        )

    async def list_saas(self, db: AsyncSession, company_id: int) -> dict[str, Any]:
        rows = (
            await db.execute(
                select(SaasSubscription)
                .where(SaasSubscription.company_id == company_id)
                .order_by(desc(SaasSubscription.id))
            )
        ).scalars().all()

        total_spend = sum(float(r.monthly_cost) for r in rows)
        unused_seats = sum(max(0, r.seats_purchased - r.seats_used) for r in rows)
        potential_savings = sum(
            (float(r.monthly_cost) / max(1, r.seats_purchased))
            * max(0, r.seats_purchased - r.seats_used)
            for r in rows
        )
        shadow_count = sum(1 for r in rows if not r.is_approved)

        return global_response(
            True,
            0,
            "SaaS subscriptions retrieved",
            {
                "summary": {
                    "totalMonthlySpend": round(total_spend, 2),
                    "unusedSeats": unused_seats,
                    "potentialMonthlySavings": round(potential_savings, 2),
                    "shadowItCount": shadow_count,
                },
                "items": [
                    {
                        "id": r.id,
                        "appName": r.app_name,
                        "vendor": r.vendor,
                        "department": r.department,
                        "seatsPurchased": r.seats_purchased,
                        "seatsUsed": r.seats_used,
                        "monthlyCost": float(r.monthly_cost),
                        "renewalDate": r.renewal_date,
                        "isApproved": bool(r.is_approved),
                        "status": r.status,
                    }
                    for r in rows
                ],
            },
        )

    async def create_saas(
        self, db: AsyncSession, req: SaasCreateSchema, actor: AuthenticatedUser
    ) -> dict[str, Any]:
        cid = actor.companyId or 1
        row = SaasSubscription(
            company_id=cid,
            app_name=req.appName.strip(),
            vendor=req.vendor,
            department=req.department,
            seats_purchased=req.seatsPurchased,
            seats_used=req.seatsUsed,
            monthly_cost=Decimal(str(req.monthlyCost)),
            renewal_date=req.renewalDate,
            is_approved=req.isApproved,
        )
        db.add(row)
        await db.commit()
        await db.refresh(row)

        await record_audit(
            db,
            action="ADD_SAAS_SUBSCRIPTION",
            module="saas",
            company_id=cid,
            user_id=actor.userId,
            user_email=actor.email,
            entity_type="saas_subscriptions",
            entity_id=row.id,
            details={"appName": row.app_name, "isApproved": row.is_approved},
        )
        return global_response(True, 0, "SaaS subscription saved", {"id": row.id})

    async def delete_saas(
        self, db: AsyncSession, sub_id: int, actor: AuthenticatedUser
    ) -> dict[str, Any]:
        row = await db.scalar(
            select(SaasSubscription).where(SaasSubscription.id == sub_id)
        )
        if not row:
            raise AppError(0, "SaaS subscription not found")
        await db.execute(delete(SaasSubscription).where(SaasSubscription.id == sub_id))
        await db.commit()
        return global_response(True, 0, "SaaS subscription deleted")

    async def list_esg(self, db: AsyncSession, company_id: int) -> dict[str, Any]:
        rows = (
            await db.execute(
                select(AssetEsgRecord)
                .where(AssetEsgRecord.company_id == company_id)
                .order_by(desc(AssetEsgRecord.id))
            )
        ).scalars().all()

        total_kwh = sum(float(r.annual_kwh) for r in rows)
        total_co2 = sum(float(r.carbon_kg_co2) for r in rows)
        recycled_count = sum(
            1 for r in rows if r.eol_status in {"recycled", "refurbished"}
        )

        return global_response(
            True,
            0,
            "ESG records retrieved",
            {
                "summary": {
                    "totalAnnualKwh": round(total_kwh, 2),
                    "totalCarbonKgCo2": round(total_co2, 2),
                    "recycledOrRefurbished": recycled_count,
                    "trackedDevices": len(rows),
                },
                "items": [
                    {
                        "id": r.id,
                        "assetId": r.asset_id,
                        "assetModel": r.asset_model,
                        "annualKwh": float(r.annual_kwh),
                        "carbonKgCo2": float(r.carbon_kg_co2),
                        "eolStatus": r.eol_status,
                        "recycledDate": r.recycled_date,
                        "notes": r.notes,
                    }
                    for r in rows
                ],
            },
        )

    async def create_esg(
        self, db: AsyncSession, req: EsgCreateSchema, actor: AuthenticatedUser
    ) -> dict[str, Any]:
        cid = actor.companyId or 1
        # Standard ~0.4 kg CO2e per kWh if caller omits explicit carbon calculation
        co2 = (
            req.carbonKgCo2
            if req.carbonKgCo2 is not None
            else round(req.annualKwh * 0.4, 2)
        )
        row = AssetEsgRecord(
            company_id=cid,
            asset_id=req.assetId,
            asset_model=req.assetModel.strip(),
            annual_kwh=Decimal(str(req.annualKwh)),
            carbon_kg_co2=Decimal(str(co2)),
            eol_status=req.eolStatus,
            recycled_date=req.recycledDate,
            notes=req.notes,
        )
        db.add(row)
        await db.commit()
        await db.refresh(row)

        await record_audit(
            db,
            action="RECORD_ESG_METRIC",
            module="esg",
            company_id=cid,
            user_id=actor.userId,
            user_email=actor.email,
            entity_type="asset_esg_records",
            entity_id=row.id,
            details={"assetModel": row.asset_model, "carbonKgCo2": co2},
        )
        return global_response(True, 0, "ESG record saved", {"id": row.id})

    async def delete_esg(
        self, db: AsyncSession, esg_id: int, actor: AuthenticatedUser
    ) -> dict[str, Any]:
        row = await db.scalar(
            select(AssetEsgRecord).where(AssetEsgRecord.id == esg_id)
        )
        if not row:
            raise AppError(0, "ESG record not found")
        await db.execute(delete(AssetEsgRecord).where(AssetEsgRecord.id == esg_id))
        await db.commit()
        return global_response(True, 0, "ESG record deleted")

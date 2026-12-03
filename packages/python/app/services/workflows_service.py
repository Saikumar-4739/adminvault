"""Workflow automation recipes, onboarding/offboarding checklists, and JIT access service."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import delete, desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.responses import AppError, global_response
from app.core.security import AuthenticatedUser
from app.models.enterprise import (
    AutomationRecipe,
    JitAccessRequest,
    OnboardingChecklist,
)
from app.schemas.enterprise import (
    ChecklistCreateSchema,
    JitRequestCreateSchema,
    RecipeCreateSchema,
)
from app.services.audit_service import record_audit

DEFAULT_ONBOARDING_TASKS = [
    {"id": "acct", "title": "Provision corporate email & SSO login", "category": "IAM", "completed": False},
    {"id": "mfa", "title": "Enroll user in TOTP MFA", "category": "Security", "completed": False},
    {"id": "laptop", "title": "Assign laptop & verify disk encryption", "category": "Assets", "completed": False},
    {"id": "apps", "title": "Grant Slack, Git & core SaaS licenses", "category": "SaaS", "completed": False},
]

DEFAULT_OFFBOARDING_TASKS = [
    {"id": "revoke", "title": "Force-logout & revoke active sessions", "category": "IAM", "completed": False},
    {"id": "suspend", "title": "Suspend user login & API keys", "category": "Security", "completed": False},
    {"id": "return", "title": "Collect hardware assets & mark returned", "category": "Assets", "completed": False},
    {"id": "reclaim", "title": "Reclaim unused SaaS seats", "category": "SaaS", "completed": False},
]


class WorkflowsService:
    """Service layer for automation recipes, lifecycle checklists, and JIT access."""

    async def list_recipes(
        self, db: AsyncSession, company_id: int
    ) -> dict[str, Any]:
        rows = (
            await db.execute(
                select(AutomationRecipe)
                .where(AutomationRecipe.company_id == company_id)
                .order_by(desc(AutomationRecipe.id))
            )
        ).scalars().all()
        return global_response(
            True,
            0,
            "Automation recipes retrieved",
            [
                {
                    "id": r.id,
                    "name": r.name,
                    "triggerEvent": r.trigger_event,
                    "conditionJson": r.condition_json or {},
                    "actionType": r.action_type,
                    "actionConfig": r.action_config or {},
                    "isActive": bool(r.is_active),
                    "runCount": r.run_count,
                    "lastRunAt": r.last_run_at.isoformat() if r.last_run_at else None,
                }
                for r in rows
            ],
        )

    async def create_recipe(
        self,
        db: AsyncSession,
        req: RecipeCreateSchema,
        actor: AuthenticatedUser,
    ) -> dict[str, Any]:
        cid = actor.companyId or 1
        row = AutomationRecipe(
            company_id=cid,
            name=req.name.strip(),
            trigger_event=req.triggerEvent,
            condition_json=req.conditionJson or {},
            action_type=req.actionType,
            action_config=req.actionConfig or {},
            is_active=req.isActive,
        )
        db.add(row)
        await db.commit()
        await db.refresh(row)

        await record_audit(
            db,
            action="CREATE_AUTOMATION_RECIPE",
            module="automation",
            company_id=cid,
            user_id=actor.userId,
            user_email=actor.email,
            entity_type="automation_recipes",
            entity_id=row.id,
            details={"name": row.name, "trigger": row.trigger_event, "action": row.action_type},
        )
        return global_response(True, 0, "Automation recipe created", {"id": row.id})

    async def trigger_recipe(
        self, db: AsyncSession, recipe_id: int, actor: AuthenticatedUser
    ) -> dict[str, Any]:
        row = await db.scalar(
            select(AutomationRecipe).where(AutomationRecipe.id == recipe_id)
        )
        if not row:
            raise AppError(0, "Recipe not found")
        row.run_count += 1
        row.last_run_at = datetime.now(UTC).replace(tzinfo=None)
        await db.commit()

        await record_audit(
            db,
            action="EXECUTE_AUTOMATION_RECIPE",
            module="automation",
            company_id=row.company_id,
            user_id=actor.userId,
            user_email=actor.email,
            entity_type="automation_recipes",
            entity_id=row.id,
            details={"name": row.name, "runCount": row.run_count},
        )
        return global_response(
            True,
            0,
            f"Recipe '{row.name}' executed",
            {"id": row.id, "runCount": row.run_count},
        )

    async def delete_recipe(
        self, db: AsyncSession, recipe_id: int, actor: AuthenticatedUser
    ) -> dict[str, Any]:
        row = await db.scalar(
            select(AutomationRecipe).where(AutomationRecipe.id == recipe_id)
        )
        if not row:
            raise AppError(0, "Recipe not found")
        await db.execute(delete(AutomationRecipe).where(AutomationRecipe.id == recipe_id))
        await db.commit()
        return global_response(True, 0, "Automation recipe deleted")

    async def list_checklists(
        self, db: AsyncSession, company_id: int
    ) -> dict[str, Any]:
        rows = (
            await db.execute(
                select(OnboardingChecklist)
                .where(OnboardingChecklist.company_id == company_id)
                .order_by(desc(OnboardingChecklist.id))
            )
        ).scalars().all()
        return global_response(
            True,
            0,
            "Checklists retrieved",
            [
                {
                    "id": c.id,
                    "employeeName": c.employee_name,
                    "employeeEmail": c.employee_email,
                    "checklistType": c.checklist_type,
                    "tasks": c.tasks,
                    "status": c.status,
                    "createdAt": c.created_at.isoformat() if c.created_at else None,
                }
                for c in rows
            ],
        )

    async def create_checklist(
        self,
        db: AsyncSession,
        req: ChecklistCreateSchema,
        actor: AuthenticatedUser,
    ) -> dict[str, Any]:
        cid = actor.companyId or 1
        tasks = (
            req.tasks
            if req.tasks
            else (
                [dict(t) for t in DEFAULT_ONBOARDING_TASKS]
                if req.checklistType == "onboarding"
                else [dict(t) for t in DEFAULT_OFFBOARDING_TASKS]
            )
        )
        row = OnboardingChecklist(
            company_id=cid,
            employee_name=req.employeeName.strip(),
            employee_email=req.employeeEmail.strip(),
            checklist_type=req.checklistType,
            tasks=tasks,
            status="in_progress",
        )
        db.add(row)
        await db.commit()
        await db.refresh(row)

        await record_audit(
            db,
            action="CREATE_LIFECYCLE_CHECKLIST",
            module="automation",
            company_id=cid,
            user_id=actor.userId,
            user_email=actor.email,
            entity_type="onboarding_checklists",
            entity_id=row.id,
            details={"type": row.checklist_type, "employee": row.employee_email},
        )
        return global_response(
            True,
            0,
            "Checklist created",
            {"id": row.id, "tasks": row.tasks, "status": row.status},
        )

    async def update_checklist(
        self,
        db: AsyncSession,
        checklist_id: int,
        tasks: list[dict[str, Any]],
        actor: AuthenticatedUser,
    ) -> dict[str, Any]:
        row = await db.scalar(
            select(OnboardingChecklist).where(OnboardingChecklist.id == checklist_id)
        )
        if not row:
            raise AppError(0, "Checklist not found")
        row.tasks = tasks
        all_done = len(tasks) > 0 and all(bool(t.get("completed")) for t in tasks)
        row.status = "completed" if all_done else "in_progress"
        await db.commit()
        return global_response(
            True,
            0,
            "Checklist updated",
            {"id": row.id, "tasks": row.tasks, "status": row.status},
        )

    async def list_jit_requests(
        self, db: AsyncSession, company_id: int
    ) -> dict[str, Any]:
        rows = (
            await db.execute(
                select(JitAccessRequest)
                .where(JitAccessRequest.company_id == company_id)
                .order_by(desc(JitAccessRequest.id))
            )
        ).scalars().all()
        now = datetime.now(UTC).replace(tzinfo=None)
        items = []
        for j in rows:
            status = j.status
            if status == "approved" and j.expires_at and j.expires_at < now:
                status = "expired"
            items.append(
                {
                    "id": j.id,
                    "userId": j.user_id,
                    "userEmail": j.user_email,
                    "requestedRole": j.requested_role,
                    "reason": j.reason,
                    "durationMinutes": j.duration_minutes,
                    "status": status,
                    "approvedBy": j.approved_by,
                    "expiresAt": j.expires_at.isoformat() if j.expires_at else None,
                    "createdAt": j.created_at.isoformat() if j.created_at else None,
                }
            )
        return global_response(True, 0, "JIT access requests retrieved", items)

    async def create_jit_request(
        self,
        db: AsyncSession,
        req: JitRequestCreateSchema,
        actor: AuthenticatedUser,
    ) -> dict[str, Any]:
        cid = actor.companyId or 1
        row = JitAccessRequest(
            company_id=cid,
            user_id=actor.userId,
            user_email=actor.email,
            requested_role=req.requestedRole,
            reason=req.reason.strip(),
            duration_minutes=req.durationMinutes,
            status="pending",
        )
        db.add(row)
        await db.commit()
        await db.refresh(row)

        await record_audit(
            db,
            action="REQUEST_JIT_ACCESS",
            module="iam",
            company_id=cid,
            user_id=actor.userId,
            user_email=actor.email,
            entity_type="jit_access_requests",
            entity_id=row.id,
            details={"requestedRole": row.requested_role, "duration": row.duration_minutes},
        )
        return global_response(
            True, 0, "JIT privileged access requested", {"id": row.id, "status": row.status}
        )

    async def approve_jit_request(
        self, db: AsyncSession, jit_id: int, actor: AuthenticatedUser
    ) -> dict[str, Any]:
        row = await db.scalar(
            select(JitAccessRequest).where(JitAccessRequest.id == jit_id)
        )
        if not row:
            raise AppError(0, "JIT request not found")
        row.status = "approved"
        row.approved_by = actor.email
        row.expires_at = datetime.now(UTC).replace(tzinfo=None) + timedelta(
            minutes=row.duration_minutes
        )
        await db.commit()

        await record_audit(
            db,
            action="APPROVE_JIT_ACCESS",
            module="iam",
            company_id=row.company_id,
            user_id=actor.userId,
            user_email=actor.email,
            entity_type="jit_access_requests",
            entity_id=row.id,
            details={"target": row.user_email, "role": row.requested_role},
        )
        return global_response(
            True,
            0,
            "JIT access approved",
            {"id": row.id, "status": row.status, "expiresAt": row.expires_at.isoformat()},
        )

    async def revoke_jit_request(
        self, db: AsyncSession, jit_id: int, actor: AuthenticatedUser
    ) -> dict[str, Any]:
        row = await db.scalar(
            select(JitAccessRequest).where(JitAccessRequest.id == jit_id)
        )
        if not row:
            raise AppError(0, "JIT request not found")
        row.status = "revoked"
        await db.commit()

        await record_audit(
            db,
            action="REVOKE_JIT_ACCESS",
            module="iam",
            company_id=row.company_id,
            user_id=actor.userId,
            user_email=actor.email,
            entity_type="jit_access_requests",
            entity_id=row.id,
        )
        return global_response(True, 0, "JIT access revoked")

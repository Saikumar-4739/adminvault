"""Service layer for Jira-style Helpdesk / Service Management."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

from sqlalchemy import desc, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.enums import UserRoleEnum
from app.core.responses import AppError, global_response
from app.core.security import AuthenticatedUser
from app.models.auth import AuthUser
from app.models.ticket import (
    Ticket,
    TicketComment,
    TicketJiraMeta,
    TicketMessage,
    TicketStatusLog,
    TicketWorkLog,
)
from app.schemas.dynamic import CustomFieldValuesUpsertSchema
from app.schemas.ticket import (
    TicketCommentCreateSchema,
    TicketCreateSchema,
    TicketCsatSchema,
    TicketTransitionSchema,
    TicketUpdateSchema,
    TicketWorkLogCreateSchema,
)
from app.services.audit_service import record_audit
from app.services.custom_fields_service import CustomFieldsService
from app.services.intelligence_service import IntelligenceService
from app.sockets.gateway import sio

_PRIORITY_SLA_HOURS: dict[str, int] = {
    "urgent": 2,
    "high": 4,
    "medium": 8,
    "low": 24,
}

_ADMIN_ROLES = {
    UserRoleEnum.ADMIN.value,
    UserRoleEnum.SUPER_ADMIN.value,
    UserRoleEnum.SUPPORT_ADMIN.value,
    UserRoleEnum.SITE_ADMIN.value,
}


def _now_utc() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _iso(dt: datetime | None) -> str | None:
    return dt.isoformat() if dt else None


def _sla_state(ticket: Ticket) -> str:
    if ticket.ticket_status in {"resolved", "closed", "cancelled"}:
        return "met"
    if not ticket.sla_deadline:
        return "on_track"
    now = _now_utc()
    if now > ticket.sla_deadline:
        return "breached"
    if (ticket.sla_deadline - now) <= timedelta(hours=1):
        return "at_risk"
    return "on_track"


async def _emit_ticket_event(event: str, payload: dict[str, Any], ticket_id: int | None = None) -> None:
    try:
        await sio.emit(event, payload, namespace="/tickets")
        await sio.emit(event, payload, namespace="/tickets", room="admins")
        if ticket_id is not None:
            await sio.emit(event, payload, namespace="/tickets", room=f"ticket:{ticket_id}")
    except Exception:
        # Socket emission is best-effort and must never fail an API request
        pass


class TicketsService:
    """Jira-inspired Helpdesk Service Management operations."""

    def __init__(self) -> None:
        self._intelligence = IntelligenceService()
        self._custom_fields = CustomFieldsService()

    def _serialize_ticket(
        self,
        t: Ticket,
        meta: TicketJiraMeta | None,
        users_map: dict[int, AuthUser],
        comment_counts: dict[int, int] | None = None,
    ) -> dict[str, Any]:
        assignee = users_map.get(t.assign_admin_id) if t.assign_admin_id else None
        reporter = users_map.get(t.user_id) if t.user_id else None
        return {
            "id": t.id,
            "ticketCode": t.ticket_code or f"{(meta.project_key if meta else 'IT')}-{t.id}",
            "companyId": t.company_id,
            "subject": t.subject or "",
            "description": t.description or "",
            "category": t.category_enum,
            "priority": t.priority_enum,
            "severity": t.severity_enum or "medium",
            "status": t.ticket_status,
            "issueType": meta.issue_type if meta else "task",
            "projectKey": meta.project_key if meta else "IT",
            "storyPoints": meta.story_points if meta else None,
            "labels": (meta.labels or []) if meta else [],
            "sprintName": meta.sprint_name if meta else "Active Sprint",
            "epicName": meta.epic_name if meta else None,
            "parentTicketId": meta.parent_ticket_id if meta else None,
            "checklist": (meta.checklist or []) if meta else [],
            "boardOrder": meta.board_order if meta else 0,
            "assignAdminId": t.assign_admin_id,
            "assigneeName": assignee.full_name if assignee else None,
            "assigneeEmail": assignee.email if assignee else None,
            "reporterId": t.user_id,
            "reporterName": (reporter.full_name if reporter else None) or t.user_name or "User",
            "reporterEmail": (reporter.email if reporter else None) or t.contact_email,
            "employeeId": t.employee_id,
            "department": t.department,
            "location": t.location,
            "assignedGroup": t.assigned_group,
            "timeSpentMinutes": t.time_spent_minutes or 0,
            "slaDeadline": _iso(t.sla_deadline),
            "slaState": _sla_state(t),
            "escalationLevel": t.escalation_level or 0,
            "expectedCompletionDate": _iso(t.expected_completion_date),
            "resolvedAt": _iso(t.resolved_at),
            "rootCause": t.root_cause,
            "resolutionSummary": t.resolution_summary,
            "closureRemarks": t.closure_remarks,
            "internalNotes": t.internal_notes,
            "userRating": t.user_rating,
            "userFeedback": t.user_feedback,
            "commentCount": (comment_counts or {}).get(t.id, 0),
            "createdAt": _iso(t.created_at),
            "updatedAt": _iso(t.updated_at),
        }

    async def _load_users_map(self, db: AsyncSession, company_id: int) -> dict[int, AuthUser]:
        users = (
            await db.execute(select(AuthUser).where(AuthUser.company_id == company_id))
        ).scalars().all()
        return {u.id: u for u in users}

    async def list_assignees(
        self, db: AsyncSession, *, company_id: int
    ) -> dict[str, Any]:
        users = (
            await db.execute(
                select(AuthUser)
                .where(AuthUser.company_id == company_id, AuthUser.status.is_(True))
                .order_by(AuthUser.full_name.asc())
            )
        ).scalars().all()
        return global_response(
            True,
            0,
            "Assignable team members retrieved",
            [
                {
                    "id": u.id,
                    "fullName": u.full_name,
                    "email": u.email,
                    "role": u.user_role,
                }
                for u in users
            ],
        )

    async def list_board(
        self,
        db: AsyncSession,
        *,
        actor: AuthenticatedUser,
        company_id: int | None = None,
        status: str | None = None,
        priority: str | None = None,
        issue_type: str | None = None,
        assignee_id: int | None = None,
        search: str | None = None,
        mine_only: bool = False,
    ) -> dict[str, Any]:
        cid = company_id or actor.companyId or 1
        filters: list[Any] = [Ticket.company_id == cid]

        if actor.role not in _ADMIN_ROLES or mine_only:
            filters.append(
                or_(Ticket.user_id == actor.userId, Ticket.assign_admin_id == actor.userId)
            )
        if status and status != "all":
            filters.append(Ticket.ticket_status == status)
        if priority and priority != "all":
            filters.append(Ticket.priority_enum == priority)
        if assignee_id:
            filters.append(Ticket.assign_admin_id == assignee_id)
        if search and search.strip():
            pat = f"%{search.strip()}%"
            filters.append(
                or_(
                    Ticket.subject.ilike(pat),
                    Ticket.ticket_code.ilike(pat),
                    Ticket.description.ilike(pat),
                )
            )

        rows = (
            await db.execute(select(Ticket).where(*filters).order_by(desc(Ticket.id)))
        ).scalars().all()
        ticket_ids = [r.id for r in rows]

        meta_map: dict[int, TicketJiraMeta] = {}
        comment_counts: dict[int, int] = {}
        if ticket_ids:
            metas = (
                await db.execute(
                    select(TicketJiraMeta).where(TicketJiraMeta.ticket_id.in_(ticket_ids))
                )
            ).scalars().all()
            meta_map = {m.ticket_id: m for m in metas}

            comments = (
                await db.execute(
                    select(TicketComment.ticket_id).where(TicketComment.ticket_id.in_(ticket_ids))
                )
            ).scalars().all()
            for tid in comments:
                comment_counts[tid] = comment_counts.get(tid, 0) + 1

        users_map = await self._load_users_map(db, cid)
        items = [self._serialize_ticket(r, meta_map.get(r.id), users_map, comment_counts) for r in rows]

        if issue_type and issue_type != "all":
            items = [i for i in items if i["issueType"] == issue_type]

        columns = {
            "open": [i for i in items if i["status"] == "open"],
            "in_progress": [i for i in items if i["status"] == "in_progress"],
            "resolved": [i for i in items if i["status"] == "resolved"],
            "closed": [i for i in items if i["status"] in {"closed", "cancelled"}],
        }

        summary = {
            "total": len(items),
            "open": len(columns["open"]),
            "inProgress": len(columns["in_progress"]),
            "resolved": len(columns["resolved"]),
            "closed": len(columns["closed"]),
            "breached": sum(1 for i in items if i["slaState"] == "breached"),
            "totalMinutesLogged": sum(i["timeSpentMinutes"] for i in items),
        }

        return global_response(
            True,
            0,
            "Helpdesk Jira board retrieved",
            {"items": items, "columns": columns, "summary": summary},
        )

    async def get_issue_detail(
        self,
        db: AsyncSession,
        *,
        ticket_id: int,
        actor: AuthenticatedUser,
    ) -> dict[str, Any]:
        ticket = (await db.execute(select(Ticket).where(Ticket.id == ticket_id))).scalar_one_or_none()
        if not ticket:
            raise AppError("Issue not found", status_code=404, code=404)

        cid = ticket.company_id or actor.companyId or 1
        meta = (
            await db.execute(select(TicketJiraMeta).where(TicketJiraMeta.ticket_id == ticket.id))
        ).scalar_one_or_none()
        users_map = await self._load_users_map(db, cid)

        comments = (
            await db.execute(
                select(TicketComment)
                .where(TicketComment.ticket_id == ticket.id)
                .order_by(TicketComment.created_at.asc())
            )
        ).scalars().all()
        work_logs = (
            await db.execute(
                select(TicketWorkLog)
                .where(TicketWorkLog.ticket_id == ticket.id)
                .order_by(desc(TicketWorkLog.created_at))
            )
        ).scalars().all()
        status_logs = (
            await db.execute(
                select(TicketStatusLog)
                .where(TicketStatusLog.ticket_id == ticket.id)
                .order_by(desc(TicketStatusLog.changed_at))
            )
        ).scalars().all()
        messages = (
            await db.execute(
                select(TicketMessage)
                .where(TicketMessage.ticket_id == ticket.id)
                .order_by(TicketMessage.created_at.asc())
            )
        ).scalars().all()

        issue = self._serialize_ticket(
            ticket, meta, users_map, {ticket.id: len(comments)}
        )
        issue["comments"] = [
            {
                "id": c.id,
                "comment": c.comment,
                "commentBy": c.comment_by,
                "authorId": c.commented_by_id,
                "authorName": (
                    users_map[c.commented_by_id].full_name
                    if c.commented_by_id and c.commented_by_id in users_map
                    else c.user_name or "User"
                ),
                "createdAt": _iso(c.created_at),
            }
            for c in comments
        ]
        issue["workLogs"] = [
            {
                "id": w.id,
                "technicianId": w.technician_id,
                "technicianName": (
                    users_map[w.technician_id].full_name
                    if w.technician_id and w.technician_id in users_map
                    else w.user_name or "Technician"
                ),
                "timeSpentMinutes": w.time_spent_minutes,
                "description": w.description,
                "startTime": _iso(w.start_time),
                "endTime": _iso(w.end_time),
                "createdAt": _iso(w.created_at),
            }
            for w in work_logs
        ]
        issue["statusHistory"] = [
            {
                "id": s.id,
                "oldStatus": s.old_status_enum,
                "newStatus": s.new_status_enum,
                "changedById": s.changed_by_admin_id,
                "changedByName": (
                    users_map[s.changed_by_admin_id].full_name
                    if s.changed_by_admin_id and s.changed_by_admin_id in users_map
                    else s.user_name or "System"
                ),
                "changedAt": _iso(s.changed_at),
            }
            for s in status_logs
        ]
        issue["messages"] = [
            {
                "id": m.id,
                "senderId": m.sender_id,
                "senderType": m.sender_type,
                "senderName": m.user_name or "User",
                "message": m.message,
                "createdAt": _iso(m.created_at),
            }
            for m in messages
        ]

        return global_response(True, 0, "Issue details retrieved", issue)

    async def create_issue(
        self,
        db: AsyncSession,
        req: TicketCreateSchema,
        *,
        actor: AuthenticatedUser,
        ip_address: str | None = None,
    ) -> dict[str, Any]:
        cid = actor.companyId or 1
        category = req.category
        priority = req.priority
        triage_suggestions: list[str] = []

        if req.autoTriage:
            triaged = self._intelligence.triage_ticket(req.subject, req.description or "")["data"]
            rec_cat = str(triaged.get("recommendedCategory", "other")).lower()
            rec_pri = str(triaged.get("recommendedPriority", "medium")).lower()
            if rec_cat in {"hardware", "software", "network", "email", "access", "real_estate", "other"}:
                category = rec_cat  # type: ignore[assignment]
            if rec_pri in {"low", "medium", "high", "urgent"}:
                priority = rec_pri  # type: ignore[assignment]
            triage_suggestions = triaged.get("suggestedActions", [])

        sla_hours = _PRIORITY_SLA_HOURS.get(priority, 8)
        now = _now_utc()
        actor_user = (
            await db.execute(select(AuthUser).where(AuthUser.id == actor.userId))
        ).scalar_one_or_none()
        reporter_name = actor_user.full_name if actor_user else actor.email

        ticket = Ticket(
            user_id=actor.userId,
            user_name=reporter_name,
            company_id=cid,
            employee_id=req.employeeId,
            assign_admin_id=req.assignAdminId,
            category_enum=category,
            priority_enum=priority,
            severity_enum=req.severity or priority,
            subject=req.subject.strip(),
            description=req.description,
            ticket_status="open",
            sla_deadline=now + timedelta(hours=sla_hours),
            sla_type=f"SLA-{sla_hours}h",
            response_due_time=now + timedelta(hours=max(1, sla_hours // 2)),
            expected_completion_date=req.expectedCompletionDate,
            department=req.department,
            location=req.location,
            contact_email=req.contactEmail or actor.email,
            contact_number=req.contactNumber,
            assigned_group=req.assignedGroup or "IT Service Desk",
        )
        db.add(ticket)
        await db.flush()

        proj_key = (req.projectKey or "IT").strip().upper()
        ticket.ticket_code = f"{proj_key}-{ticket.id}"

        meta = TicketJiraMeta(
            ticket_id=ticket.id,
            company_id=cid,
            issue_type=req.issueType,
            project_key=proj_key,
            story_points=req.storyPoints,
            labels=req.labels,
            sprint_name=req.sprintName or "Active Sprint",
            epic_name=req.epicName,
            parent_ticket_id=req.parentTicketId,
            checklist=[c.model_dump() for c in req.checklist],
        )
        db.add(meta)

        status_log = TicketStatusLog(
            ticket_id=ticket.id,
            user_id=actor.userId,
            user_name=reporter_name,
            company_id=cid,
            old_status_enum=None,
            new_status_enum="open",
            changed_by_admin_id=actor.userId,
            changed_at=now,
        )
        db.add(status_log)

        if triage_suggestions:
            db.add(
                TicketComment(
                    ticket_id=ticket.id,
                    user_id=actor.userId,
                    user_name="AI Triage Assistant",
                    company_id=cid,
                    comment="AI Triage Suggestions:\n• " + "\n• ".join(triage_suggestions),
                    comment_by="system",
                    commented_by_id=actor.userId,
                )
            )

        await db.commit()
        await db.refresh(ticket)
        await db.refresh(meta)

        if req.customFields:
            await self._custom_fields.upsert_values(
                db,
                CustomFieldValuesUpsertSchema(
                    entityType="tickets",
                    recordId=str(ticket.id),
                    companyId=cid,
                    values=req.customFields,
                ),
                actor,
            )

        await record_audit(
            db,
            action="TICKET_CREATED",
            module="tickets",
            company_id=cid,
            user_id=actor.userId,
            user_email=actor.email,
            user_name=reporter_name,
            entity_type="ticket",
            entity_id=str(ticket.id),
            details={"ticketCode": ticket.ticket_code, "issueType": meta.issue_type, "priority": priority},
            ip_address=ip_address,
        )

        users_map = await self._load_users_map(db, cid)
        payload = self._serialize_ticket(ticket, meta, users_map)
        await _emit_ticket_event("ticketCreated", payload, ticket.id)
        return global_response(True, 0, f"Issue {ticket.ticket_code} created", payload)

    async def update_issue(
        self,
        db: AsyncSession,
        ticket_id: int,
        req: TicketUpdateSchema,
        *,
        actor: AuthenticatedUser,
        ip_address: str | None = None,
    ) -> dict[str, Any]:
        ticket = (await db.execute(select(Ticket).where(Ticket.id == ticket_id))).scalar_one_or_none()
        if not ticket:
            raise AppError("Issue not found", status_code=404, code=404)

        cid = ticket.company_id or actor.companyId or 1
        meta = (
            await db.execute(select(TicketJiraMeta).where(TicketJiraMeta.ticket_id == ticket.id))
        ).scalar_one_or_none()
        if not meta:
            meta = TicketJiraMeta(ticket_id=ticket.id, company_id=cid)
            db.add(meta)

        old_status = ticket.ticket_status
        if req.subject is not None:
            ticket.subject = req.subject.strip()
        if req.description is not None:
            ticket.description = req.description
        if req.category is not None:
            ticket.category_enum = req.category
        if req.priority is not None:
            ticket.priority_enum = req.priority
        if req.severity is not None:
            ticket.severity_enum = req.severity
        if req.assignAdminId is not None:
            ticket.assign_admin_id = req.assignAdminId if req.assignAdminId > 0 else None
        if req.assignedGroup is not None:
            ticket.assigned_group = req.assignedGroup
        if req.department is not None:
            ticket.department = req.department
        if req.location is not None:
            ticket.location = req.location
        if req.internalNotes is not None:
            ticket.internal_notes = req.internalNotes
        if req.rootCause is not None:
            ticket.root_cause = req.rootCause
        if req.resolutionSummary is not None:
            ticket.resolution_summary = req.resolutionSummary
        if req.closureRemarks is not None:
            ticket.closure_remarks = req.closureRemarks
        if req.expectedCompletionDate is not None:
            ticket.expected_completion_date = req.expectedCompletionDate

        if req.issueType is not None:
            meta.issue_type = req.issueType
        if req.projectKey is not None:
            meta.project_key = req.projectKey.strip().upper()
            ticket.ticket_code = f"{meta.project_key}-{ticket.id}"
        if req.storyPoints is not None:
            meta.story_points = req.storyPoints
        if req.labels is not None:
            meta.labels = req.labels
        if req.sprintName is not None:
            meta.sprint_name = req.sprintName
        if req.epicName is not None:
            meta.epic_name = req.epicName
        if req.parentTicketId is not None:
            meta.parent_ticket_id = req.parentTicketId
        if req.checklist is not None:
            meta.checklist = [c.model_dump() for c in req.checklist]
        if req.boardOrder is not None:
            meta.board_order = req.boardOrder

        if req.status is not None and req.status != old_status:
            self._apply_status_change(db, ticket, old_status, req.status, actor)

        await db.commit()
        await db.refresh(ticket)
        await db.refresh(meta)

        await record_audit(
            db,
            action="TICKET_UPDATED",
            module="tickets",
            company_id=cid,
            user_id=actor.userId,
            user_email=actor.email,
            entity_type="ticket",
            entity_id=str(ticket.id),
            details={"ticketCode": ticket.ticket_code, "status": ticket.ticket_status},
            ip_address=ip_address,
        )

        users_map = await self._load_users_map(db, cid)
        payload = self._serialize_ticket(ticket, meta, users_map)
        await _emit_ticket_event("ticketUpdated", payload, ticket.id)
        return global_response(True, 0, f"Issue {ticket.ticket_code} updated", payload)

    def _apply_status_change(
        self,
        db: AsyncSession,
        ticket: Ticket,
        old_status: str,
        new_status: str,
        actor: AuthenticatedUser,
    ) -> None:
        now = _now_utc()
        ticket.ticket_status = new_status
        if new_status in {"resolved", "closed"} and not ticket.resolved_at:
            ticket.resolved_at = now
            ticket.resolved_by = actor.userId
        elif new_status in {"open", "in_progress"}:
            ticket.resolved_at = None

        db.add(
            TicketStatusLog(
                ticket_id=ticket.id,
                user_id=actor.userId,
                user_name=actor.email,
                company_id=ticket.company_id,
                old_status_enum=old_status,
                new_status_enum=new_status,
                changed_by_admin_id=actor.userId,
                changed_at=now,
            )
        )

    async def transition_issue(
        self,
        db: AsyncSession,
        ticket_id: int,
        req: TicketTransitionSchema,
        *,
        actor: AuthenticatedUser,
        ip_address: str | None = None,
    ) -> dict[str, Any]:
        ticket = (await db.execute(select(Ticket).where(Ticket.id == ticket_id))).scalar_one_or_none()
        if not ticket:
            raise AppError("Issue not found", status_code=404, code=404)

        cid = ticket.company_id or actor.companyId or 1
        old_status = ticket.ticket_status
        if req.resolutionSummary is not None:
            ticket.resolution_summary = req.resolutionSummary
        if req.closureRemarks is not None:
            ticket.closure_remarks = req.closureRemarks

        if req.status != old_status:
            self._apply_status_change(db, ticket, old_status, req.status, actor)

        meta = (
            await db.execute(select(TicketJiraMeta).where(TicketJiraMeta.ticket_id == ticket.id))
        ).scalar_one_or_none()
        if meta and req.boardOrder is not None:
            meta.board_order = req.boardOrder

        await db.commit()
        await db.refresh(ticket)

        await record_audit(
            db,
            action="TICKET_TRANSITIONED",
            module="tickets",
            company_id=cid,
            user_id=actor.userId,
            user_email=actor.email,
            entity_type="ticket",
            entity_id=str(ticket.id),
            details={"ticketCode": ticket.ticket_code, "from": old_status, "to": req.status},
            ip_address=ip_address,
        )

        users_map = await self._load_users_map(db, cid)
        payload = self._serialize_ticket(ticket, meta, users_map)
        await _emit_ticket_event("ticketUpdated", payload, ticket.id)
        return global_response(True, 0, f"Moved {ticket.ticket_code} to {req.status}", payload)

    async def add_comment(
        self,
        db: AsyncSession,
        ticket_id: int,
        req: TicketCommentCreateSchema,
        *,
        actor: AuthenticatedUser,
    ) -> dict[str, Any]:
        ticket = (await db.execute(select(Ticket).where(Ticket.id == ticket_id))).scalar_one_or_none()
        if not ticket:
            raise AppError("Issue not found", status_code=404, code=404)

        actor_user = (
            await db.execute(select(AuthUser).where(AuthUser.id == actor.userId))
        ).scalar_one_or_none()
        author_name = actor_user.full_name if actor_user else actor.email
        comment_by = req.commentBy or ("admin" if actor.role in _ADMIN_ROLES else "employee")

        row = TicketComment(
            ticket_id=ticket.id,
            user_id=actor.userId,
            user_name=author_name,
            company_id=ticket.company_id or actor.companyId or 1,
            comment=req.comment.strip(),
            comment_by=comment_by,
            commented_by_id=actor.userId,
        )
        db.add(row)
        await db.commit()
        await db.refresh(row)

        payload = {
            "id": row.id,
            "ticketId": ticket.id,
            "comment": row.comment,
            "commentBy": row.comment_by,
            "authorId": row.commented_by_id,
            "authorName": author_name,
            "createdAt": _iso(row.created_at),
        }
        await _emit_ticket_event("ticketCommentAdded", payload, ticket.id)
        return global_response(True, 0, "Comment added", payload)

    async def add_work_log(
        self,
        db: AsyncSession,
        ticket_id: int,
        req: TicketWorkLogCreateSchema,
        *,
        actor: AuthenticatedUser,
    ) -> dict[str, Any]:
        ticket = (await db.execute(select(Ticket).where(Ticket.id == ticket_id))).scalar_one_or_none()
        if not ticket:
            raise AppError("Issue not found", status_code=404, code=404)

        actor_user = (
            await db.execute(select(AuthUser).where(AuthUser.id == actor.userId))
        ).scalar_one_or_none()
        tech_name = actor_user.full_name if actor_user else actor.email
        now = _now_utc()

        log = TicketWorkLog(
            ticket_id=ticket.id,
            user_id=actor.userId,
            user_name=tech_name,
            company_id=ticket.company_id or actor.companyId or 1,
            technician_id=actor.userId,
            start_time=req.startTime or (now - timedelta(minutes=req.timeSpentMinutes)),
            end_time=req.endTime or now,
            time_spent_minutes=req.timeSpentMinutes,
            description=req.description,
        )
        db.add(log)
        ticket.time_spent_minutes = (ticket.time_spent_minutes or 0) + req.timeSpentMinutes

        await db.commit()
        await db.refresh(log)
        await db.refresh(ticket)

        payload = {
            "id": log.id,
            "ticketId": ticket.id,
            "technicianId": log.technician_id,
            "technicianName": tech_name,
            "timeSpentMinutes": log.time_spent_minutes,
            "totalTicketMinutes": ticket.time_spent_minutes,
            "description": log.description,
            "createdAt": _iso(log.created_at),
        }
        await _emit_ticket_event("ticketUpdated", {"id": ticket.id, "timeSpentMinutes": ticket.time_spent_minutes}, ticket.id)
        return global_response(True, 0, "Work log recorded", payload)

    async def rate_issue(
        self,
        db: AsyncSession,
        ticket_id: int,
        req: TicketCsatSchema,
        *,
        actor: AuthenticatedUser,
    ) -> dict[str, Any]:
        ticket = (await db.execute(select(Ticket).where(Ticket.id == ticket_id))).scalar_one_or_none()
        if not ticket:
            raise AppError("Issue not found", status_code=404, code=404)

        ticket.user_rating = req.rating
        ticket.user_feedback = req.feedback
        await db.commit()
        return global_response(
            True,
            0,
            "CSAT rating recorded",
            {"ticketId": ticket.id, "userRating": ticket.user_rating, "userFeedback": ticket.user_feedback},
        )

    async def delete_issue(
        self,
        db: AsyncSession,
        ticket_id: int,
        *,
        actor: AuthenticatedUser,
        ip_address: str | None = None,
    ) -> dict[str, Any]:
        ticket = (await db.execute(select(Ticket).where(Ticket.id == ticket_id))).scalar_one_or_none()
        if not ticket:
            raise AppError("Issue not found", status_code=404, code=404)

        code = ticket.ticket_code
        cid = ticket.company_id or actor.companyId or 1

        for model_cls in (TicketJiraMeta, TicketComment, TicketWorkLog, TicketStatusLog, TicketMessage):
            rows = (
                await db.execute(select(model_cls).where(model_cls.ticket_id == ticket.id))
            ).scalars().all()
            for r in rows:
                await db.delete(r)
        await db.delete(ticket)
        await db.commit()

        await record_audit(
            db,
            action="TICKET_DELETED",
            module="tickets",
            company_id=cid,
            user_id=actor.userId,
            user_email=actor.email,
            entity_type="ticket",
            entity_id=str(ticket_id),
            details={"ticketCode": code},
            ip_address=ip_address,
        )
        return global_response(True, 0, f"Issue {code} deleted", {"id": ticket_id})

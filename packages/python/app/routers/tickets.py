"""Jira-style Helpdesk / Service Management router."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.enums import UserRoleEnum
from app.core.security import AuthenticatedUser, get_current_user, require_roles
from app.schemas.ticket import (
    TicketCommentCreateSchema,
    TicketCreateSchema,
    TicketCsatSchema,
    TicketTransitionSchema,
    TicketUpdateSchema,
    TicketWorkLogCreateSchema,
)
from app.services.tickets_service import TicketsService

router = APIRouter(prefix="/tickets", tags=["tickets"])
service = TicketsService()

_ADMIN_ROLES = [
    UserRoleEnum.ADMIN,
    UserRoleEnum.SUPER_ADMIN,
    UserRoleEnum.SUPPORT_ADMIN,
    UserRoleEnum.SITE_ADMIN,
]


@router.get("")
@router.get("/board")
async def get_board(
    companyId: int | None = Query(default=None),
    status: str | None = Query(default=None),
    priority: str | None = Query(default=None),
    issueType: str | None = Query(default=None),
    assigneeId: int | None = Query(default=None),
    search: str | None = Query(default=None),
    mineOnly: bool = Query(default=False),
    db: AsyncSession = Depends(get_db),
    actor: AuthenticatedUser = Depends(get_current_user),
) -> dict[str, Any]:
    return await service.list_board(
        db,
        actor=actor,
        company_id=companyId,
        status=status,
        priority=priority,
        issue_type=issueType,
        assignee_id=assigneeId,
        search=search,
        mine_only=mineOnly,
    )


@router.get("/assignees")
async def list_assignees(
    companyId: int | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
    actor: AuthenticatedUser = Depends(get_current_user),
) -> dict[str, Any]:
    return await service.list_assignees(db, company_id=companyId or actor.companyId or 1)


@router.get("/{ticket_id}")
async def get_issue_detail(
    ticket_id: int,
    db: AsyncSession = Depends(get_db),
    actor: AuthenticatedUser = Depends(get_current_user),
) -> dict[str, Any]:
    return await service.get_issue_detail(db, ticket_id=ticket_id, actor=actor)


@router.post("")
async def create_issue(
    payload: TicketCreateSchema,
    request: Request,
    db: AsyncSession = Depends(get_db),
    actor: AuthenticatedUser = Depends(get_current_user),
) -> dict[str, Any]:
    ip = request.client.host if request.client else None
    return await service.create_issue(db, payload, actor=actor, ip_address=ip)


@router.put("/{ticket_id}")
async def update_issue(
    ticket_id: int,
    payload: TicketUpdateSchema,
    request: Request,
    db: AsyncSession = Depends(get_db),
    actor: AuthenticatedUser = Depends(get_current_user),
) -> dict[str, Any]:
    ip = request.client.host if request.client else None
    return await service.update_issue(db, ticket_id, payload, actor=actor, ip_address=ip)


@router.post("/{ticket_id}/transition")
async def transition_issue(
    ticket_id: int,
    payload: TicketTransitionSchema,
    request: Request,
    db: AsyncSession = Depends(get_db),
    actor: AuthenticatedUser = Depends(get_current_user),
) -> dict[str, Any]:
    ip = request.client.host if request.client else None
    return await service.transition_issue(db, ticket_id, payload, actor=actor, ip_address=ip)


@router.post("/{ticket_id}/comments")
async def add_comment(
    ticket_id: int,
    payload: TicketCommentCreateSchema,
    db: AsyncSession = Depends(get_db),
    actor: AuthenticatedUser = Depends(get_current_user),
) -> dict[str, Any]:
    return await service.add_comment(db, ticket_id, payload, actor=actor)


@router.post("/{ticket_id}/work-logs")
async def add_work_log(
    ticket_id: int,
    payload: TicketWorkLogCreateSchema,
    db: AsyncSession = Depends(get_db),
    actor: AuthenticatedUser = Depends(get_current_user),
) -> dict[str, Any]:
    return await service.add_work_log(db, ticket_id, payload, actor=actor)


@router.post("/{ticket_id}/csat")
async def rate_issue(
    ticket_id: int,
    payload: TicketCsatSchema,
    db: AsyncSession = Depends(get_db),
    actor: AuthenticatedUser = Depends(get_current_user),
) -> dict[str, Any]:
    return await service.rate_issue(db, ticket_id, payload, actor=actor)


@router.delete("/{ticket_id}")
async def delete_issue(
    ticket_id: int,
    request: Request,
    db: AsyncSession = Depends(get_db),
    actor: AuthenticatedUser = Depends(require_roles(*_ADMIN_ROLES)),
) -> dict[str, Any]:
    ip = request.client.host if request.client else None
    return await service.delete_issue(db, ticket_id, actor=actor, ip_address=ip)

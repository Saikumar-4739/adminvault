"""Intelligence router (/api/intelligence/*): NL search, AI triage, SaaS & ESG."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.enums import UserRoleEnum
from app.core.responses import error_to_response
from app.core.security import AuthenticatedUser, get_current_user, require_roles
from app.schemas.enterprise import (
    EsgCreateSchema,
    NlSearchSchema,
    SaasCreateSchema,
    TicketTriageSchema,
)
from app.services.intelligence_service import IntelligenceService

router = APIRouter(
    prefix="/intelligence",
    tags=["AI, SaaS & ESG"],
    dependencies=[Depends(get_current_user)],
)
intelligence_service = IntelligenceService()
admin_guard = require_roles(
    UserRoleEnum.ADMIN, UserRoleEnum.SUPER_ADMIN, UserRoleEnum.SITE_ADMIN
)


@router.post("/nl-search")
async def nl_search(
    req: NlSearchSchema,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    try:
        return await intelligence_service.nl_search(
            db, company_id=current_user.companyId or 1, query=req.query
        )
    except Exception as exc:
        return error_to_response(exc)


@router.post("/triage-ticket")
async def triage_ticket(req: TicketTriageSchema) -> dict[str, Any]:
    try:
        return intelligence_service.triage_ticket(req.subject, req.description)
    except Exception as exc:
        return error_to_response(exc)


@router.get("/saas")
async def list_saas(
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    try:
        return await intelligence_service.list_saas(db, current_user.companyId or 1)
    except Exception as exc:
        return error_to_response(exc)


@router.post("/saas")
async def create_saas(
    req: SaasCreateSchema,
    current_user: AuthenticatedUser = Depends(admin_guard),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    try:
        return await intelligence_service.create_saas(db, req, current_user)
    except Exception as exc:
        return error_to_response(exc)


@router.delete("/saas/{sub_id}")
async def delete_saas(
    sub_id: int,
    current_user: AuthenticatedUser = Depends(admin_guard),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    try:
        return await intelligence_service.delete_saas(db, sub_id, current_user)
    except Exception as exc:
        return error_to_response(exc)


@router.get("/esg")
async def list_esg(
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    try:
        return await intelligence_service.list_esg(db, current_user.companyId or 1)
    except Exception as exc:
        return error_to_response(exc)


@router.post("/esg")
async def create_esg(
    req: EsgCreateSchema,
    current_user: AuthenticatedUser = Depends(admin_guard),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    try:
        return await intelligence_service.create_esg(db, req, current_user)
    except Exception as exc:
        return error_to_response(exc)


@router.delete("/esg/{esg_id}")
async def delete_esg(
    esg_id: int,
    current_user: AuthenticatedUser = Depends(admin_guard),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    try:
        return await intelligence_service.delete_esg(db, esg_id, current_user)
    except Exception as exc:
        return error_to_response(exc)

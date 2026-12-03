"""Company Info router matching /api/company-info/* endpoints."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.responses import error_to_response
from app.core.security import get_current_user
from app.schemas.company import (
    CreateCompanySchema,
    DeleteCompanySchema,
    GetCompanySchema,
    UpdateCompanySchema,
)
from app.services.company_service import CompanyService

router = APIRouter(
    prefix="/company-info",
    tags=["Company Info"],
    dependencies=[Depends(get_current_user)],
)
company_service = CompanyService()


@router.post("/createCompany")
async def create_company(
    req: CreateCompanySchema,
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    try:
        return await company_service.create_company(db, req)
    except Exception as exc:
        return error_to_response(exc)


@router.post("/updateCompany")
async def update_company(
    req: UpdateCompanySchema,
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    try:
        return await company_service.update_company(db, req)
    except Exception as exc:
        return error_to_response(exc)


@router.post("/getCompany")
async def get_company(
    req: GetCompanySchema,
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    try:
        return await company_service.get_company(db, req.id)
    except Exception as exc:
        return error_to_response(exc)


@router.post("/getAllCompanies")
async def get_all_companies(db: AsyncSession = Depends(get_db)) -> dict[str, Any]:
    try:
        return await company_service.get_all_companies(db)
    except Exception as exc:
        return error_to_response(exc)


@router.post("/getAllCompaniesDropdown")
async def get_all_companies_dropdown(db: AsyncSession = Depends(get_db)) -> dict[str, Any]:
    try:
        return await company_service.get_all_companies_dropdown(db)
    except Exception as exc:
        return error_to_response(exc)


@router.post("/deleteCompany")
async def delete_company(
    req: DeleteCompanySchema,
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    try:
        return await company_service.delete_company(db, req.id)
    except Exception as exc:
        return error_to_response(exc)

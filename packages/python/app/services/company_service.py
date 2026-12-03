"""CompanyInfo business logic mirroring NestJS CompanyInfoService."""

from __future__ import annotations

from datetime import date, datetime
from typing import Any

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.responses import AppError, global_response
from app.models.company import CompanyInfo
from app.models.employee import Employee
from app.schemas.company import CreateCompanySchema, UpdateCompanySchema
from app.services.audit_service import record_audit


def _extract_year(est_date: str | date | datetime) -> int | None:
    if isinstance(est_date, (date, datetime)):
        return est_date.year
    text = str(est_date).strip()
    if not text:
        return None
    try:
        return datetime.fromisoformat(text.replace("Z", "+00:00")).year
    except ValueError:
        if len(text) >= 4 and text[:4].isdigit():
            return int(text[:4])
        return None


def _company_to_dict(c: CompanyInfo) -> dict[str, Any]:
    return {
        "id": c.id,
        "companyName": c.company_name,
        "location": c.location,
        "estDate": c.est_date,
        "email": c.email,
        "phone": c.phone,
        "slackBotToken": c.slack_bot_token,
        "slackWorkspaceId": c.slack_workspace_id,
    }


class CompanyService:
    """Service layer for company_info CRUD."""

    async def create_company(self, db: AsyncSession, req: CreateCompanySchema) -> dict[str, Any]:
        if not req.companyName or not req.location or not req.estDate:
            raise AppError(0, "Company name, Location and Establishment date are required")

        existing = await db.scalar(
            select(CompanyInfo).where(CompanyInfo.company_name == req.companyName)
        )
        if existing:
            raise AppError(0, "Company with this name already exists")

        if req.email:
            email_exists = await db.scalar(
                select(CompanyInfo).where(CompanyInfo.email == req.email)
            )
            if email_exists:
                raise AppError(0, "Email already in use")

        if req.phone:
            phone_exists = await db.scalar(
                select(CompanyInfo).where(CompanyInfo.phone == req.phone)
            )
            if phone_exists:
                raise AppError(0, "Phone number already in use")

        year = _extract_year(req.estDate)
        if year is not None and year > 2026:
            raise AppError(0, "Establishment year cannot be in the future (max 2026)")

        est_date_str = (
            req.estDate.isoformat()[:10]
            if isinstance(req.estDate, (date, datetime))
            else str(req.estDate)
        )

        company = CompanyInfo(
            company_name=req.companyName,
            location=req.location,
            est_date=est_date_str,
            email=req.email,
            phone=req.phone,
            user_id=req.userId,
            slack_bot_token=req.slackBotToken,
            slack_workspace_id=req.slackWorkspaceId,
        )
        db.add(company)
        await db.commit()
        await db.refresh(company)
        await record_audit(
            db,
            action="CREATE_COMPANY",
            module="company-info",
            company_id=company.id,
            user_id=req.userId,
            entity_type="company_info",
            entity_id=company.id,
            details={"companyName": company.company_name, "location": company.location},
        )
        return global_response(True, 0, "Company created successfully")

    async def update_company(self, db: AsyncSession, req: UpdateCompanySchema) -> dict[str, Any]:
        if not req.id:
            raise AppError(0, "Company ID is required")

        company = await db.scalar(select(CompanyInfo).where(CompanyInfo.id == req.id))
        if not company:
            raise AppError(0, "Company not found")

        if req.companyName is not None and req.companyName.strip() == "":
            raise AppError(0, "Company name cannot be empty")

        if req.email:
            email_exists = await db.scalar(
                select(CompanyInfo).where(
                    CompanyInfo.email == req.email, CompanyInfo.id != req.id
                )
            )
            if email_exists:
                raise AppError(0, "Email already in use")

        if req.phone:
            phone_exists = await db.scalar(
                select(CompanyInfo).where(
                    CompanyInfo.phone == req.phone, CompanyInfo.id != req.id
                )
            )
            if phone_exists:
                raise AppError(0, "Phone number already in use")

        if req.estDate is not None:
            year = _extract_year(req.estDate)
            if year is not None and year > 2026:
                raise AppError(0, "Establishment year cannot be in the future (max 2026)")

        updated = False
        if req.companyName is not None:
            company.company_name = req.companyName
            updated = True
        if req.location is not None:
            company.location = req.location
            updated = True
        if req.estDate is not None:
            company.est_date = (
                req.estDate.isoformat()[:10]
                if isinstance(req.estDate, (date, datetime))
                else str(req.estDate)
            )
            updated = True
        if req.email is not None:
            company.email = req.email
            updated = True
        if req.phone is not None:
            company.phone = req.phone
            updated = True
        if req.userId is not None:
            company.user_id = req.userId
            updated = True
        if req.slackBotToken is not None:
            company.slack_bot_token = req.slackBotToken
            updated = True
        if req.slackWorkspaceId is not None:
            company.slack_workspace_id = req.slackWorkspaceId
            updated = True

        if not updated:
            raise AppError(0, "No valid fields provided for update")

        await db.commit()
        await record_audit(
            db,
            action="UPDATE_COMPANY",
            module="company-info",
            company_id=company.id,
            user_id=req.userId,
            entity_type="company_info",
            entity_id=company.id,
            details={"companyName": company.company_name},
        )
        return global_response(True, 0, "Company updated successfully")

    async def get_company(self, db: AsyncSession, company_id: int) -> dict[str, Any]:
        if not company_id:
            raise AppError(0, "Company ID is required")

        company = await db.scalar(select(CompanyInfo).where(CompanyInfo.id == company_id))
        if not company:
            raise AppError(0, "Company not found")

        return {
            "status": True,
            "code": 0,
            "message": "Company retrieved successfully",
            "data": [_company_to_dict(company)],
        }

    async def get_all_companies(self, db: AsyncSession) -> dict[str, Any]:
        result = await db.execute(select(CompanyInfo))
        companies = result.scalars().all()
        return {
            "status": True,
            "code": 0,
            "message": "Companies retrieved successfully",
            "data": [_company_to_dict(c) for c in companies],
        }

    async def get_all_companies_dropdown(self, db: AsyncSession) -> dict[str, Any]:
        result = await db.execute(select(CompanyInfo.id, CompanyInfo.company_name))
        rows = result.all()
        return {
            "status": True,
            "code": 0,
            "message": "Companies retrieved successfully",
            "data": [{"id": row.id, "name": row.company_name} for row in rows],
        }

    async def delete_company(self, db: AsyncSession, company_id: int) -> dict[str, Any]:
        if not company_id:
            raise AppError(0, "Company ID is required")

        company = await db.scalar(select(CompanyInfo).where(CompanyInfo.id == company_id))
        if not company:
            raise AppError(0, "Company not found")

        employees_count = await db.scalar(
            select(func.count())
            .select_from(Employee)
            .where(Employee.company_id == company_id, Employee.deleted_at.is_(None))
        )
        if employees_count and employees_count > 0:
            raise AppError(
                0,
                f"Cannot delete company as it is associated with {employees_count} employee(s)",
            )

        await db.execute(delete(CompanyInfo).where(CompanyInfo.id == company_id))
        await db.commit()
        await record_audit(
            db,
            action="DELETE_COMPANY",
            module="company-info",
            company_id=company_id,
            entity_type="company_info",
            entity_id=company_id,
            details={"companyName": company.company_name},
        )
        return global_response(True, 0, "Company deleted successfully")

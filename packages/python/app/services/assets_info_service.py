"""Assets Info service layer."""

from __future__ import annotations

from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import desc, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.responses import AppError, global_response
from app.core.security import AuthenticatedUser
from app.models.asset import AssetInfo, AssetType, DeviceConfig
from app.models.company import CompanyInfo
from app.models.employee import Employee
from app.schemas.asset import AssetInfoCreateSchema, AssetInfoUpdateSchema
from app.services.audit_service import record_audit


def _parse_date(val: date | str | None) -> date | None:
    if val is None or val == "":
        return None
    if isinstance(val, date):
        return val
    return date.fromisoformat(str(val)[:10])


def _asset_to_dict(
    asset: AssetInfo,
    *,
    employee: Employee | None = None,
    previous_employee: Employee | None = None,
    company: CompanyInfo | None = None,
    asset_type: AssetType | None = None,
) -> dict[str, Any]:
    return {
        "id": asset.id,
        "companyId": asset.company_id,
        "companyName": company.company_name if company else None,
        "deviceId": asset.device_id,
        "assetTypeName": asset_type.name if asset_type else None,
        "deviceConfigId": asset.device_config_id,
        "model": asset.model,
        "serialNumber": asset.serial_number,
        "boxNo": asset.box_no,
        "configuration": asset.configuration,
        "assignedToEmployeeId": asset.assigned_to_employee_id,
        "assignedToName": (
            f"{employee.first_name} {employee.last_name}".strip()
            if employee
            else None
        ),
        "assignedToEmail": employee.email if employee else None,
        "previousUserEmployeeId": asset.previous_user_employee_id,
        "previousUserName": (
            f"{previous_employee.first_name} {previous_employee.last_name}".strip()
            if previous_employee
            else None
        ),
        "purchaseDate": asset.purchase_date,
        "warrantyExpiry": asset.warranty_expiry,
        "userAssignedDate": asset.user_assigned_date.isoformat()
        if asset.user_assigned_date
        else None,
        "lastReturnDate": asset.last_return_date.isoformat()
        if asset.last_return_date
        else None,
        "assetStatusEnum": asset.asset_status_enum,
        "complianceStatus": asset.compliance_status,
        "encryptionStatus": asset.encryption_status,
        "batteryLevel": asset.battery_level,
        "storageAvailable": asset.storage_available,
        "purchaseCost": float(asset.purchase_cost)
        if asset.purchase_cost is not None
        else 0.0,
        "currentValue": float(asset.current_value)
        if asset.current_value is not None
        else 0.0,
        "depreciationMethod": asset.depreciation_method or "STRAIGHT_LINE",
        "usefulLifeYears": asset.useful_life_years or 5,
        "salvageValue": float(asset.salvage_value)
        if asset.salvage_value is not None
        else 0.0,
        "createdAt": asset.created_at.isoformat() if asset.created_at else None,
        "updatedAt": asset.updated_at.isoformat() if asset.updated_at else None,
    }


class AssetsInfoService:
    """Service layer for Assets Info directory, lookups & CRUD."""

    async def get_lookups(
        self, db: AsyncSession, *, company_id: int | None = None
    ) -> dict[str, Any]:
        companies = (
            await db.execute(select(CompanyInfo).order_by(CompanyInfo.company_name.asc()))
        ).scalars().all()
        asset_types = (
            await db.execute(
                select(AssetType)
                .where(AssetType.is_active.is_(True))
                .order_by(AssetType.name.asc())
            )
        ).scalars().all()
        device_configs = (
            await db.execute(
                select(DeviceConfig)
                .where(DeviceConfig.is_active.is_(True))
                .order_by(DeviceConfig.model.asc())
            )
        ).scalars().all()

        emp_filters = [Employee.deleted_at.is_(None)]
        if company_id:
            emp_filters.append(Employee.company_id == company_id)
        employees = (
            await db.execute(
                select(Employee)
                .where(*emp_filters)
                .order_by(Employee.first_name.asc(), Employee.last_name.asc())
            )
        ).scalars().all()

        return global_response(
            True,
            0,
            "Asset lookups retrieved",
            {
                "companies": [
                    {"id": c.id, "name": c.company_name} for c in companies
                ],
                "assetTypes": [{"id": t.id, "name": t.name} for t in asset_types],
                "deviceConfigs": [
                    {
                        "id": dc.id,
                        "name": f"{dc.laptop_company or ''} {dc.model or ''}".strip()
                        or f"Config #{dc.id}",
                        "model": dc.model,
                        "configuration": dc.configuration,
                        "ram": dc.ram,
                        "storage": dc.storage,
                    }
                    for dc in device_configs
                ],
                "employees": [
                    {
                        "id": e.id,
                        "fullName": f"{e.first_name} {e.last_name}".strip(),
                        "email": e.email,
                        "companyId": e.company_id,
                    }
                    for e in employees
                ],
            },
        )

    async def list_assets(
        self,
        db: AsyncSession,
        *,
        company_id: int | None = None,
        search: str | None = None,
        status: str | None = None,
        compliance: str | None = None,
    ) -> dict[str, Any]:
        filters = [AssetInfo.deleted_at.is_(None)]
        if company_id:
            filters.append(AssetInfo.company_id == company_id)
        if status:
            filters.append(AssetInfo.asset_status_enum == status)
        if compliance:
            filters.append(AssetInfo.compliance_status == compliance)
        if search:
            pattern = f"%{search}%"
            filters.append(
                or_(
                    AssetInfo.model.ilike(pattern),
                    AssetInfo.serial_number.ilike(pattern),
                    AssetInfo.box_no.ilike(pattern),
                    AssetInfo.configuration.ilike(pattern),
                )
            )

        assets = (
            await db.execute(
                select(AssetInfo).where(*filters).order_by(desc(AssetInfo.id))
            )
        ).scalars().all()

        emp_ids = {
            eid
            for a in assets
            for eid in (a.assigned_to_employee_id, a.previous_user_employee_id)
            if eid is not None
        }
        employees_by_id: dict[int, Employee] = {}
        if emp_ids:
            emps = (
                await db.execute(select(Employee).where(Employee.id.in_(emp_ids)))
            ).scalars().all()
            employees_by_id = {e.id: e for e in emps}

        company_ids = {a.company_id for a in assets if a.company_id is not None}
        companies_by_id: dict[int, CompanyInfo] = {}
        if company_ids:
            comps = (
                await db.execute(
                    select(CompanyInfo).where(CompanyInfo.id.in_(company_ids))
                )
            ).scalars().all()
            companies_by_id = {c.id: c for c in comps}

        type_ids = {a.device_id for a in assets if a.device_id is not None}
        types_by_id: dict[int, AssetType] = {}
        if type_ids:
            atypes = (
                await db.execute(select(AssetType).where(AssetType.id.in_(type_ids)))
            ).scalars().all()
            types_by_id = {t.id: t for t in atypes}

        items = [
            _asset_to_dict(
                a,
                employee=employees_by_id.get(a.assigned_to_employee_id),
                previous_employee=employees_by_id.get(a.previous_user_employee_id),
                company=companies_by_id.get(a.company_id),
                asset_type=types_by_id.get(a.device_id),
            )
            for a in assets
        ]
        return global_response(True, 0, "Assets info retrieved", items)

    async def get_stats(
        self, db: AsyncSession, *, company_id: int | None = None
    ) -> dict[str, Any]:
        filters = [AssetInfo.deleted_at.is_(None)]
        if company_id:
            filters.append(AssetInfo.company_id == company_id)

        rows = (await db.execute(select(AssetInfo).where(*filters))).scalars().all()
        return global_response(
            True,
            0,
            "Assets stats retrieved",
            {
                "total": len(rows),
                "available": sum(1 for a in rows if a.asset_status_enum == "available"),
                "inUse": sum(1 for a in rows if a.asset_status_enum == "in_use"),
                "maintenance": sum(1 for a in rows if a.asset_status_enum == "maintenance"),
                "retired": sum(1 for a in rows if a.asset_status_enum == "retired"),
                "encrypted": sum(1 for a in rows if a.encryption_status == "encrypted"),
                "compliant": sum(1 for a in rows if a.compliance_status == "compliant"),
            },
        )

    async def get_asset(self, db: AsyncSession, asset_id: int) -> dict[str, Any]:
        asset = await db.scalar(
            select(AssetInfo).where(
                AssetInfo.id == asset_id, AssetInfo.deleted_at.is_(None)
            )
        )
        if not asset:
            raise AppError(0, "Asset not found")

        emp = (
            await db.scalar(
                select(Employee).where(Employee.id == asset.assigned_to_employee_id)
            )
            if asset.assigned_to_employee_id
            else None
        )
        prev_emp = (
            await db.scalar(
                select(Employee).where(Employee.id == asset.previous_user_employee_id)
            )
            if asset.previous_user_employee_id
            else None
        )
        comp = (
            await db.scalar(select(CompanyInfo).where(CompanyInfo.id == asset.company_id))
            if asset.company_id
            else None
        )
        atype = (
            await db.scalar(select(AssetType).where(AssetType.id == asset.device_id))
            if asset.device_id
            else None
        )
        return global_response(
            True,
            0,
            "Asset retrieved",
            _asset_to_dict(
                asset,
                employee=emp,
                previous_employee=prev_emp,
                company=comp,
                asset_type=atype,
            ),
        )

    async def create_asset(
        self,
        db: AsyncSession,
        req: AssetInfoCreateSchema,
        actor: AuthenticatedUser,
    ) -> dict[str, Any]:
        existing = await db.scalar(
            select(AssetInfo).where(AssetInfo.serial_number == req.serialNumber.strip())
        )
        if existing:
            raise AppError(
                0, f"Asset with serial number '{req.serialNumber}' already exists"
            )

        company_id = req.companyId or actor.companyId or 1
        purchase_cost = Decimal(str(req.purchaseCost or 0))
        current_value = (
            Decimal(str(req.currentValue))
            if req.currentValue is not None and req.currentValue > 0
            else purchase_cost
        )
        asset = AssetInfo(
            company_id=company_id,
            user_id=actor.userId,
            user_name=actor.email,
            device_id=req.deviceId,
            device_config_id=req.deviceConfigId,
            model=req.model,
            serial_number=req.serialNumber.strip(),
            box_no=req.boxNo,
            configuration=req.configuration,
            assigned_to_employee_id=req.assignedToEmployeeId,
            previous_user_employee_id=req.previousUserEmployeeId,
            purchase_date=req.purchaseDate,
            warranty_expiry=req.warrantyExpiry,
            user_assigned_date=_parse_date(req.userAssignedDate),
            last_return_date=_parse_date(req.lastReturnDate),
            asset_status_enum=req.assetStatusEnum,
            compliance_status=req.complianceStatus,
            encryption_status=req.encryptionStatus,
            battery_level=req.batteryLevel,
            storage_available=req.storageAvailable,
            purchase_cost=purchase_cost,
            current_value=current_value,
            depreciation_method=req.depreciationMethod,
            useful_life_years=req.usefulLifeYears or 5,
            salvage_value=Decimal(str(req.salvageValue or 0)),
        )
        db.add(asset)
        await db.commit()
        await db.refresh(asset)

        await record_audit(
            db,
            action="CREATE_ASSET_INFO",
            module="assets-info",
            company_id=company_id,
            user_id=actor.userId,
            user_email=actor.email,
            entity_type="asset_info",
            entity_id=asset.id,
            details={"serialNumber": asset.serial_number, "model": asset.model},
        )
        return await self.get_asset(db, asset.id)

    async def update_asset(
        self,
        db: AsyncSession,
        asset_id: int,
        req: AssetInfoUpdateSchema,
        actor: AuthenticatedUser,
    ) -> dict[str, Any]:
        asset = await db.scalar(
            select(AssetInfo).where(
                AssetInfo.id == asset_id, AssetInfo.deleted_at.is_(None)
            )
        )
        if not asset:
            raise AppError(0, "Asset not found")

        if req.serialNumber is not None and req.serialNumber.strip() != asset.serial_number:
            dup = await db.scalar(
                select(AssetInfo).where(
                    AssetInfo.serial_number == req.serialNumber.strip(),
                    AssetInfo.id != asset_id,
                )
            )
            if dup:
                raise AppError(0, f"Serial number '{req.serialNumber}' is already in use")
            asset.serial_number = req.serialNumber.strip()

        if req.companyId is not None:
            asset.company_id = req.companyId
        if req.deviceId is not None:
            asset.device_id = req.deviceId
        if req.deviceConfigId is not None:
            asset.device_config_id = req.deviceConfigId
        if req.model is not None:
            asset.model = req.model
        if req.boxNo is not None:
            asset.box_no = req.boxNo
        if req.configuration is not None:
            asset.configuration = req.configuration
        if "assignedToEmployeeId" in req.model_fields_set:
            asset.assigned_to_employee_id = req.assignedToEmployeeId
        if "previousUserEmployeeId" in req.model_fields_set:
            asset.previous_user_employee_id = req.previousUserEmployeeId
        if req.purchaseDate is not None:
            asset.purchase_date = req.purchaseDate
        if req.warrantyExpiry is not None:
            asset.warranty_expiry = req.warrantyExpiry
        if "userAssignedDate" in req.model_fields_set:
            asset.user_assigned_date = _parse_date(req.userAssignedDate)
        if "lastReturnDate" in req.model_fields_set:
            asset.last_return_date = _parse_date(req.lastReturnDate)
        if req.assetStatusEnum is not None:
            asset.asset_status_enum = req.assetStatusEnum
        if req.complianceStatus is not None:
            asset.compliance_status = req.complianceStatus
        if req.encryptionStatus is not None:
            asset.encryption_status = req.encryptionStatus
        if "batteryLevel" in req.model_fields_set:
            asset.battery_level = req.batteryLevel
        if req.storageAvailable is not None:
            asset.storage_available = req.storageAvailable
        if req.purchaseCost is not None:
            asset.purchase_cost = Decimal(str(req.purchaseCost))
        if req.currentValue is not None:
            asset.current_value = Decimal(str(req.currentValue))
        if req.depreciationMethod is not None:
            asset.depreciation_method = req.depreciationMethod
        if req.usefulLifeYears is not None:
            asset.useful_life_years = req.usefulLifeYears
        if req.salvageValue is not None:
            asset.salvage_value = Decimal(str(req.salvageValue))

        await db.commit()

        await record_audit(
            db,
            action="UPDATE_ASSET_INFO",
            module="assets-info",
            company_id=asset.company_id,
            user_id=actor.userId,
            user_email=actor.email,
            entity_type="asset_info",
            entity_id=asset.id,
            details={"serialNumber": asset.serial_number},
        )
        return await self.get_asset(db, asset.id)

    async def delete_asset(
        self, db: AsyncSession, asset_id: int, actor: AuthenticatedUser
    ) -> dict[str, Any]:
        asset = await db.scalar(
            select(AssetInfo).where(
                AssetInfo.id == asset_id, AssetInfo.deleted_at.is_(None)
            )
        )
        if not asset:
            raise AppError(0, "Asset not found")

        asset.deleted_at = datetime.now(UTC).replace(tzinfo=None)
        await db.commit()

        await record_audit(
            db,
            action="DELETE_ASSET_INFO",
            module="assets-info",
            company_id=asset.company_id,
            user_id=actor.userId,
            user_email=actor.email,
            entity_type="asset_info",
            entity_id=asset.id,
            details={"serialNumber": asset.serial_number},
        )
        return global_response(True, 0, "Asset deleted successfully")

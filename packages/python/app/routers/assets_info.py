"""Assets Info router (/api/assets-info/*)."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.responses import error_to_response
from app.core.security import AuthenticatedUser, get_current_user
from app.schemas.asset import AssetInfoCreateSchema, AssetInfoUpdateSchema
from app.services.assets_info_service import AssetsInfoService

router = APIRouter(
    prefix="/assets-info",
    tags=["Assets Info"],
    dependencies=[Depends(get_current_user)],
)
assets_info_service = AssetsInfoService()


@router.get("")
@router.get("/")
async def list_assets(
    search: str | None = Query(default=None),
    status: str | None = Query(default=None),
    compliance: str | None = Query(default=None),
    companyId: int | None = Query(default=None),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    try:
        cid = companyId if companyId is not None else current_user.companyId
        return await assets_info_service.list_assets(
            db, company_id=cid, search=search, status=status, compliance=compliance
        )
    except Exception as exc:
        return error_to_response(exc)


@router.get("/stats")
async def get_stats(
    companyId: int | None = Query(default=None),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    try:
        cid = companyId if companyId is not None else current_user.companyId
        return await assets_info_service.get_stats(db, company_id=cid)
    except Exception as exc:
        return error_to_response(exc)


@router.get("/lookups")
async def get_lookups(
    companyId: int | None = Query(default=None),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    try:
        cid = companyId if companyId is not None else current_user.companyId
        return await assets_info_service.get_lookups(db, company_id=cid)
    except Exception as exc:
        return error_to_response(exc)


@router.get("/{asset_id}")
async def get_asset(
    asset_id: int,
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    try:
        return await assets_info_service.get_asset(db, asset_id)
    except Exception as exc:
        return error_to_response(exc)


@router.post("")
@router.post("/")
async def create_asset(
    req: AssetInfoCreateSchema,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    try:
        return await assets_info_service.create_asset(db, req, current_user)
    except Exception as exc:
        return error_to_response(exc)


@router.put("/{asset_id}")
async def update_asset(
    asset_id: int,
    req: AssetInfoUpdateSchema,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    try:
        return await assets_info_service.update_asset(db, asset_id, req, current_user)
    except Exception as exc:
        return error_to_response(exc)


@router.delete("/{asset_id}")
async def delete_asset(
    asset_id: int,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    try:
        return await assets_info_service.delete_asset(db, asset_id, current_user)
    except Exception as exc:
        return error_to_response(exc)

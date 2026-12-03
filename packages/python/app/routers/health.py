"""Health and root API endpoints."""

from __future__ import annotations

from fastapi import APIRouter

router = APIRouter(tags=["Health"])


@router.get("/")
async def get_data() -> dict[str, str]:
    return {"message": "Hello API"}


@router.get("/health")
async def health_check() -> dict[str, object]:
    return {"status": True, "code": 0, "message": "OK"}

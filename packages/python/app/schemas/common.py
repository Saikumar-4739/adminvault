"""Common request/response Pydantic schemas."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel


class GlobalResponseSchema(BaseModel):
    status: bool
    code: int
    message: str
    data: Any | None = None


class IdRequestSchema(BaseModel):
    id: int


class CompanyIdRequestSchema(BaseModel):
    companyId: int

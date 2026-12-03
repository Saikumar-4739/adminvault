"""Pydantic schemas for IAM, multi-tenant, integrations, workflows, SaaS & ESG."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


class UserStatusUpdateSchema(BaseModel):
    status: bool


class MfaVerifySchema(BaseModel):
    code: str = Field(min_length=6, max_length=10)


class TenantSettingsUpdateSchema(BaseModel):
    companyId: int | None = None
    status: Literal["active", "suspended"] | None = None
    domain: str | None = None
    timezone: str | None = None
    language: str | None = None
    currency: str | None = None
    primaryColor: str | None = None
    logoUrl: str | None = None
    passwordMinLength: int | None = Field(default=None, ge=6, le=64)
    requireMfa: bool | None = None
    sessionTimeoutMinutes: int | None = Field(default=None, ge=5, le=10080)
    retentionDays: int | None = Field(default=None, ge=30, le=3650)
    featureFlags: dict[str, Any] | None = None


class ApiKeyCreateSchema(BaseModel):
    name: str = Field(min_length=1, max_length=150)
    scopes: list[str] = ["read:assets", "read:users"]
    expiresInDays: int | None = Field(default=90, ge=1, le=3650)


class WebhookCreateSchema(BaseModel):
    name: str = Field(min_length=1, max_length=150)
    url: str = Field(min_length=8, max_length=500)
    events: list[str] = ["audit:created", "asset:created"]
    isActive: bool = True


class RecipeCreateSchema(BaseModel):
    name: str = Field(min_length=1, max_length=150)
    triggerEvent: str
    conditionJson: dict[str, Any] | None = None
    actionType: str
    actionConfig: dict[str, Any] | None = None
    isActive: bool = True


class ChecklistCreateSchema(BaseModel):
    employeeName: str = Field(min_length=1, max_length=200)
    employeeEmail: str = Field(min_length=3, max_length=255)
    checklistType: Literal["onboarding", "offboarding"] = "onboarding"
    tasks: list[dict[str, Any]] | None = None


class ChecklistUpdateSchema(BaseModel):
    tasks: list[dict[str, Any]]


class JitRequestCreateSchema(BaseModel):
    requestedRole: str
    reason: str = Field(min_length=3, max_length=1000)
    durationMinutes: int = Field(default=60, ge=15, le=1440)


class NlSearchSchema(BaseModel):
    query: str = Field(min_length=1, max_length=300)


class TicketTriageSchema(BaseModel):
    subject: str = Field(min_length=1, max_length=300)
    description: str = ""


class SaasCreateSchema(BaseModel):
    appName: str = Field(min_length=1, max_length=150)
    vendor: str | None = None
    department: str | None = None
    seatsPurchased: int = Field(default=1, ge=1)
    seatsUsed: int = Field(default=0, ge=0)
    monthlyCost: float = Field(default=0.0, ge=0.0)
    renewalDate: str | None = None
    isApproved: bool = True


class EsgCreateSchema(BaseModel):
    assetId: int | None = None
    assetModel: str = Field(min_length=1, max_length=200)
    annualKwh: float = Field(default=45.0, ge=0.0)
    carbonKgCo2: float | None = Field(default=None, ge=0.0)
    eolStatus: Literal["active", "recycled", "refurbished", "e_waste"] = "active"
    recycledDate: str | None = None
    notes: str | None = None

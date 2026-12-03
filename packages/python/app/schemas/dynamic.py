"""Pydantic schemas for dynamic custom fields, role menus, and audit logs."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field

EntityType = Literal["assets", "employees", "tickets"]
FieldType = Literal[
    "text", "number", "select", "date", "boolean", "textarea", "email", "url"
]


class CustomFieldCreateSchema(BaseModel):
    companyId: int | None = None
    entityType: EntityType
    fieldKey: str | None = None
    label: str = Field(min_length=1, max_length=150)
    fieldType: FieldType = "text"
    options: list[str] | None = None
    placeholder: str | None = None
    defaultValue: str | None = None
    isRequired: bool = False
    isActive: bool = True
    sortOrder: int = 0


class CustomFieldUpdateSchema(BaseModel):
    label: str | None = None
    fieldType: FieldType | None = None
    options: list[str] | None = None
    placeholder: str | None = None
    defaultValue: str | None = None
    isRequired: bool | None = None
    isActive: bool | None = None
    sortOrder: int | None = None


class CustomFieldValuesUpsertSchema(BaseModel):
    companyId: int | None = None
    entityType: EntityType
    recordId: str | int
    values: dict[str, Any]


class RoleMenuUpdateSchema(BaseModel):
    menus: list[dict[str, Any]]


class AuditLogCreateSchema(BaseModel):
    action: str
    module: str
    entityType: str | None = None
    entityId: str | int | None = None
    details: dict[str, Any] | None = None

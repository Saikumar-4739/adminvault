"""Company info Pydantic schemas."""

from __future__ import annotations

from datetime import date, datetime

from pydantic import BaseModel


class CreateCompanySchema(BaseModel):
    companyName: str
    location: str
    estDate: str | date | datetime
    email: str | None = None
    phone: str | None = None
    userId: int | None = None
    slackBotToken: str | None = None
    slackWorkspaceId: str | None = None


class UpdateCompanySchema(BaseModel):
    id: int
    companyName: str | None = None
    location: str | None = None
    estDate: str | date | datetime | None = None
    email: str | None = None
    phone: str | None = None
    userId: int | None = None
    slackBotToken: str | None = None
    slackWorkspaceId: str | None = None


class DeleteCompanySchema(BaseModel):
    id: int


class GetCompanySchema(BaseModel):
    id: int


class CompanyResponseItemSchema(BaseModel):
    id: int
    companyName: str
    location: str
    estDate: str | date | datetime
    email: str | None = None
    phone: str | None = None
    slackBotToken: str | None = None
    slackWorkspaceId: str | None = None


class CompanyResponseSchema(BaseModel):
    status: bool
    code: int
    message: str
    data: list[CompanyResponseItemSchema] = []


class CompanyDropdownItemSchema(BaseModel):
    id: int
    name: str


class CompanyDropdownResponseSchema(BaseModel):
    status: bool
    code: int
    message: str
    data: list[CompanyDropdownItemSchema] = []

"""Auth and user management Pydantic schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, EmailStr

from app.core.enums import UserRoleEnum


class RegisterUserSchema(BaseModel):
    fullName: str
    companyId: int
    email: EmailStr
    phNumber: str | None = None
    password: str
    role: UserRoleEnum = UserRoleEnum.USER


class UpdateUserSchema(BaseModel):
    id: int | None = None
    fullName: str | None = None
    companyId: int | None = None
    email: EmailStr | None = None
    phNumber: str | None = None
    password: str | None = None
    role: UserRoleEnum | None = None


class DeleteUserSchema(BaseModel):
    email: EmailStr


class LoginUserSchema(BaseModel):
    email: EmailStr
    password: str
    latitude: float | None = None
    longitude: float | None = None


class LogoutUserSchema(BaseModel):
    email: EmailStr
    token: str | None = None


class RefreshTokenSchema(BaseModel):
    refreshToken: str


class RequestAccessSchema(BaseModel):
    name: str
    email: EmailStr
    description: str | None = None
    status: str | None = None


class ForgotPasswordSchema(BaseModel):
    email: EmailStr


class ResetPasswordSchema(BaseModel):
    email: EmailStr
    newPassword: str


class VerifyPasswordSchema(BaseModel):
    password: str


class AccessRequestIdSchema(BaseModel):
    id: int


class UserResponseSchema(BaseModel):
    id: int
    fullName: str
    companyId: int
    email: str
    phNumber: str | None = None
    role: str


class LoginResponseSchema(BaseModel):
    status: bool
    code: int
    message: str
    userInfo: UserResponseSchema | None = None
    accessToken: str | None = None
    refreshToken: str | None = None
    menus: list[dict[str, Any]] | None = None


class UsersResponseSchema(BaseModel):
    id: int
    fullName: str
    email: str
    phNumber: str | None = None
    companyId: int
    userRole: str
    status: bool
    lastLogin: datetime | None = None
    roles: str | None = None
    createdAt: datetime | None = None
    updatedAt: datetime | None = None


class GetAllUsersResponseSchema(BaseModel):
    status: bool
    code: int
    message: str
    users: list[UsersResponseSchema] = []


class UserAccessRequestSchema(BaseModel):
    id: int
    name: str
    email: str
    description: str | None = None
    status: str
    createdAt: datetime | None = None


class AccessRequestsListResponseSchema(BaseModel):
    status: bool
    code: int
    message: str
    requests: list[UserAccessRequestSchema] = []


class SendTicketCreatedEmailSchema(BaseModel):
    ticket: dict[str, Any]
    recipientEmail: EmailStr
    roleName: str = "User"


class SendPasswordResetEmailSchema(BaseModel):
    email: EmailStr
    token: str

"""Email administration router matching /api/administration/email/* endpoints."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.responses import error_to_response, global_response
from app.core.security import get_current_user
from app.schemas.auth import (
    RequestAccessSchema,
    SendPasswordResetEmailSchema,
    SendTicketCreatedEmailSchema,
)
from app.services.email_service import EmailService

router = APIRouter(
    prefix="/administration/email",
    tags=["Email Settings"],
    dependencies=[Depends(get_current_user)],
)
email_service = EmailService()


@router.post("/sendTicketCreatedEmail")
async def send_ticket_created_email(req: SendTicketCreatedEmailSchema) -> dict[str, Any]:
    try:
        sent = await email_service.send_ticket_created_email(
            req.ticket, req.recipientEmail, req.roleName
        )
        return global_response(
            sent,
            200 if sent else 500,
            "Email sent successfully" if sent else "Failed to send email",
        )
    except Exception as exc:
        return error_to_response(exc)


@router.post("/sendPasswordResetEmail")
async def send_password_reset_email(req: SendPasswordResetEmailSchema) -> dict[str, Any]:
    try:
        sent = await email_service.send_password_reset_email(req.email, req.token)
        return global_response(
            sent,
            200 if sent else 500,
            "Email sent successfully" if sent else "Failed to send email",
        )
    except Exception as exc:
        return error_to_response(exc)


@router.post("/sendAccessRequestEmail")
async def send_access_request_email(req: RequestAccessSchema) -> dict[str, Any]:
    try:
        sent = await email_service.send_access_request_email(req.name, req.email)
        return global_response(
            sent,
            200 if sent else 500,
            "Email sent successfully" if sent else "Failed to send email",
        )
    except Exception as exc:
        return error_to_response(exc)


@router.get("/getAllAccessRequests")
async def get_all_access_requests(db: AsyncSession = Depends(get_db)) -> dict[str, Any]:
    try:
        requests = await email_service.get_all_access_requests(db)
        return global_response(True, 200, "Access requests fetched successfully", requests)
    except Exception as exc:
        return error_to_response(exc)

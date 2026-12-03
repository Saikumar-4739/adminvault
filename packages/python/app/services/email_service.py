"""SMTP email service mirroring NestJS EmailInfoService."""

from __future__ import annotations

import asyncio
import html
import logging
import smtplib
from email.message import EmailMessage
from typing import Any
from urllib.parse import quote

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.models.auth import AccessRequest

logger = logging.getLogger("adminvault.email")


def _utcnow_naive_str(value: Any) -> str:
    return str(value)[:10] if value else ""


class EmailService:
    """Handles outbound transactional emails via Gmail SMTP."""

    def __init__(self) -> None:
        self.settings = get_settings()

    def _send_smtp(self, msg: EmailMessage) -> bool:
        email_user = self.settings.email_user
        email_pass = self.settings.email_pass
        if not email_user or not email_pass:
            logger.warning("EMAIL_USER or EMAIL_PASS missing; skipping email send.")
            return False

        with smtplib.SMTP("smtp.gmail.com", 587, timeout=15) as server:
            server.ehlo()
            server.starttls()
            server.login(email_user, email_pass)
            server.send_message(msg)
        return True

    async def _send_html_email(
        self,
        *,
        from_label: str,
        to_email: str,
        subject: str,
        html_body: str,
        reply_to: str | None = None,
    ) -> bool:
        email_user = self.settings.email_user
        if not email_user or not self.settings.email_pass:
            logger.warning("EMAIL_USER or EMAIL_PASS missing; email not sent to %s", to_email)
            return False

        msg = EmailMessage()
        msg["From"] = f'"{from_label}" <{email_user}>'
        msg["To"] = to_email
        msg["Subject"] = subject
        if reply_to:
            msg["Reply-To"] = reply_to
        msg.set_content("Please view this email in an HTML-capable client.")
        msg.add_alternative(html_body, subtype="html")

        try:
            return await asyncio.to_thread(self._send_smtp, msg)
        except Exception as exc:
            logger.error("Failed to send email to %s: %s", to_email, exc)
            return False

    async def send_access_request_email(self, name: str, email: str) -> bool:
        admin_email = self.settings.admin_email or self.settings.email_user
        if not admin_email:
            return False

        safe_name = html.escape(name)
        safe_email = html.escape(email)
        frontend_url = self.settings.frontend_url

        admin_html = f"""
<div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto; color: #333; line-height: 1.6; border: 1px solid #eee; border-radius: 8px; padding: 20px;">
  <div style="border-bottom: 2px solid #4f46e5; padding-bottom: 10px; margin-bottom: 20px;">
    <h2 style="color: #4f46e5; margin: 0;">Admin Vault</h2>
  </div>
  <p>Hello <strong>Admin</strong>,</p>
  <p>A new access request has been submitted by <strong>{safe_name}</strong> ({safe_email}).</p>
  <div style="text-align: center; margin: 30px 0;">
    <a href="{frontend_url}/users-management" style="background: #4f46e5; color: #ffffff; padding: 12px 24px; text-decoration: none; border-radius: 6px; font-weight: bold; display: inline-block;">
      Review Access Request
    </a>
  </div>
</div>"""

        sent_admin = await self._send_html_email(
            from_label="Admin Vault System",
            to_email=admin_email,
            subject=f"[Priority: Action Required] New Access Request from {name}",
            html_body=admin_html,
            reply_to=email,
        )
        if not sent_admin:
            return False

        ack_html = f"""
<div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto; color: #333; line-height: 1.6; border: 1px solid #eee; border-radius: 8px; padding: 20px;">
  <div style="border-bottom: 2px solid #4f46e5; padding-bottom: 10px; margin-bottom: 20px;">
    <h2 style="color: #4f46e5; margin: 0;">Admin Vault</h2>
  </div>
  <p>Hello <strong>{safe_name}</strong>,</p>
  <p>Thank you for your interest in <strong>Admin Vault</strong>. We've successfully received your request for access.</p>
  <p>Our administrative team is currently reviewing your application. You will receive a separate email once your access has been approved.</p>
</div>"""

        await self._send_html_email(
            from_label="Admin Vault Security",
            to_email=email,
            subject="Acknowledgement: We've received your access request",
            html_body=ack_html,
        )
        return True

    async def send_password_reset_email(self, email: str, token: str) -> bool:
        reset_link = f"{self.settings.frontend_url}/reset-password?token={quote(token)}"
        html_body = f"""
<div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto; color: #333; line-height: 1.6; border: 1px solid #eee; border-radius: 8px; padding: 20px;">
  <div style="border-bottom: 2px solid #ef4444; padding-bottom: 10px; margin-bottom: 20px;">
    <h2 style="color: #ef4444; margin: 0;">Admin Vault Security</h2>
  </div>
  <p>Hello,</p>
  <p>We received a request to reset your Admin Vault password. This link will expire in 60 minutes.</p>
  <div style="text-align: center; margin: 30px 0;">
    <a href="{reset_link}" style="background: #ef4444; color: #ffffff; padding: 12px 24px; text-decoration: none; border-radius: 6px; font-weight: bold; display: inline-block;">
      Reset My Password
    </a>
  </div>
</div>"""
        return await self._send_html_email(
            from_label="Admin Vault Security",
            to_email=email,
            subject="[Security] Password Reset Request",
            html_body=html_body,
        )

    async def send_ticket_created_email(
        self, ticket: dict[str, Any], recipient_email: str, role_name: str
    ) -> bool:
        ticket_code = html.escape(str(ticket.get("ticketCode", "")))
        subject_text = html.escape(str(ticket.get("subject", "")))
        priority = html.escape(str(ticket.get("priorityEnum", "LOW")))
        ticket_id = quote(str(ticket.get("id", "")))
        frontend_url = self.settings.frontend_url

        html_body = f"""
<div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto; color: #333; line-height: 1.6; border: 1px solid #eee; border-radius: 8px; padding: 20px;">
  <div style="border-bottom: 2px solid #4f46e5; padding-bottom: 10px; margin-bottom: 20px;">
    <h2 style="color: #4f46e5; margin: 0;">Admin Vault Support</h2>
  </div>
  <p>Hello <strong>{html.escape(role_name)}</strong>,</p>
  <p>Ticket <strong>{ticket_code}</strong> ({priority}) has been created: {subject_text}</p>
  <div style="text-align: center; margin: 30px 0;">
    <a href="{frontend_url}/support?ticketId={ticket_id}" style="background: #4f46e5; color: #ffffff; padding: 12px 24px; text-decoration: none; border-radius: 6px; font-weight: bold; display: inline-block;">
      View Ticket Progress
    </a>
  </div>
</div>"""
        return await self._send_html_email(
            from_label="Admin Vault Support",
            to_email=recipient_email,
            subject=f"[Ticket Received] {ticket.get('ticketCode', '')} - {ticket.get('subject', '')}",
            html_body=html_body,
        )

    async def get_all_access_requests(self, db: AsyncSession) -> list[dict[str, Any]]:
        result = await db.execute(
            select(AccessRequest).order_by(desc(AccessRequest.createdAt))
        )
        rows = result.scalars().all()
        return [
            {
                "id": r.id,
                "name": r.name,
                "email": r.email,
                "description": r.description,
                "status": r.status,
                "createdAt": r.createdAt,
                "updatedAt": r.updatedAt,
            }
            for r in rows
        ]

"""SQLAlchemy models for Helpdesk / Jira-style Service Management."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import (
    JSON,
    BigInteger,
    DateTime,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base

_PK_BIGINT = BigInteger().with_variant(Integer, "sqlite")


class Ticket(Base):
    __tablename__ = "tickets"

    id: Mapped[int] = mapped_column(_PK_BIGINT, primary_key=True, autoincrement=True)
    user_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    user_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    company_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now(), onupdate=func.now()
    )
    ticket_code: Mapped[str | None] = mapped_column(String(50), nullable=True)
    employee_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    assign_admin_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    category_enum: Mapped[str] = mapped_column(String(50), nullable=False, default="other")
    priority_enum: Mapped[str] = mapped_column(String(20), nullable=False, default="medium")
    subject: Mapped[str | None] = mapped_column(Text, nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    response: Mapped[str | None] = mapped_column(Text, nullable=True)
    ticket_status: Mapped[str] = mapped_column(String(30), nullable=False, default="open")
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    sla_deadline: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    time_spent_minutes: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    expected_completion_date: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    sub_category: Mapped[str | None] = mapped_column(String(100), nullable=True)
    severity_enum: Mapped[str | None] = mapped_column(String(20), nullable=True)
    department: Mapped[str | None] = mapped_column(String(100), nullable=True)
    contact_number: Mapped[str | None] = mapped_column(String(50), nullable=True)
    location: Mapped[str | None] = mapped_column(String(100), nullable=True)
    contact_email: Mapped[str | None] = mapped_column(String(100), nullable=True)
    assigned_group: Mapped[str | None] = mapped_column(String(100), nullable=True)
    sla_type: Mapped[str | None] = mapped_column(String(50), nullable=True)
    response_due_time: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    escalation_level: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    admin_comments: Mapped[str | None] = mapped_column(Text, nullable=True)
    user_comments: Mapped[str | None] = mapped_column(Text, nullable=True)
    internal_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    root_cause: Mapped[str | None] = mapped_column(Text, nullable=True)
    resolution_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    resolved_by: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    closure_remarks: Mapped[str | None] = mapped_column(Text, nullable=True)
    user_rating: Mapped[int | None] = mapped_column(Integer, nullable=True)
    user_feedback: Mapped[str | None] = mapped_column(Text, nullable=True)


class TicketJiraMeta(Base):
    """Companion Jira-style metadata table auto-created without altering legacy tickets."""

    __tablename__ = "ticket_jira_meta"

    id: Mapped[int] = mapped_column(_PK_BIGINT, primary_key=True, autoincrement=True)
    ticket_id: Mapped[int] = mapped_column(BigInteger, nullable=False, unique=True)
    company_id: Mapped[int] = mapped_column(BigInteger, nullable=False, default=1)
    issue_type: Mapped[str] = mapped_column(String(40), nullable=False, default="task")
    project_key: Mapped[str] = mapped_column(String(20), nullable=False, default="IT")
    story_points: Mapped[int | None] = mapped_column(Integer, nullable=True)
    labels: Mapped[list[str] | None] = mapped_column(JSON, nullable=True)
    sprint_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    epic_name: Mapped[str | None] = mapped_column(String(150), nullable=True)
    parent_ticket_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    board_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    checklist: Mapped[list[dict[str, Any]] | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now(), onupdate=func.now()
    )


class TicketComment(Base):
    __tablename__ = "ticket_comments"

    id: Mapped[int] = mapped_column(_PK_BIGINT, primary_key=True, autoincrement=True)
    user_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    user_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    company_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now(), onupdate=func.now()
    )
    ticket_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    comment: Mapped[str | None] = mapped_column(Text, nullable=True)
    comment_by: Mapped[str] = mapped_column(String(20), nullable=False, default="admin")
    commented_by_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)


class TicketWorkLog(Base):
    __tablename__ = "ticket_work_logs"

    id: Mapped[int] = mapped_column(_PK_BIGINT, primary_key=True, autoincrement=True)
    user_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    user_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    company_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now(), onupdate=func.now()
    )
    ticket_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    technician_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    start_time: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    end_time: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    time_spent_minutes: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)


class TicketStatusLog(Base):
    __tablename__ = "ticket_status_logs"

    id: Mapped[int] = mapped_column(_PK_BIGINT, primary_key=True, autoincrement=True)
    user_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    user_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    company_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now(), onupdate=func.now()
    )
    ticket_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    old_status_enum: Mapped[str | None] = mapped_column(String(30), nullable=True)
    new_status_enum: Mapped[str] = mapped_column(String(30), nullable=False)
    changed_by_admin_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    changed_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now()
    )


class TicketMessage(Base):
    __tablename__ = "ticket_messages"

    id: Mapped[int] = mapped_column(_PK_BIGINT, primary_key=True, autoincrement=True)
    user_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    user_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    company_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now(), onupdate=func.now()
    )
    ticket_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    sender_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    sender_type: Mapped[str | None] = mapped_column(String(20), nullable=True)
    message: Mapped[str | None] = mapped_column(Text, nullable=True)
    attachments: Mapped[str | None] = mapped_column(Text, nullable=True)

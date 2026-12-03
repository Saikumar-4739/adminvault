"""SQLAlchemy model for employees."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from sqlalchemy import BigInteger, Boolean, DateTime, Enum, Integer, Numeric, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.core.enums import EmployeeStatusEnum


def _enum_values(enum_cls: type) -> list[str]:
    return [member.value for member in enum_cls]


class Employee(Base):
    __tablename__ = "employees"

    id: Mapped[int] = mapped_column(
        BigInteger().with_variant(Integer, "sqlite"),
        primary_key=True,
        autoincrement=True,
    )
    user_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    user_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    company_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now(), onupdate=func.now()
    )
    first_name: Mapped[str] = mapped_column(String(100), nullable=False)
    last_name: Mapped[str] = mapped_column(String(100), nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False)
    ph_number: Mapped[str | None] = mapped_column(String(50), nullable=True)
    emp_status: Mapped[str] = mapped_column(
        Enum(EmployeeStatusEnum, values_callable=_enum_values, name="emp_status_enum"),
        nullable=False,
        default=EmployeeStatusEnum.ACTIVE.value,
    )
    billing_amount: Mapped[Decimal | None] = mapped_column(Numeric(10, 2), nullable=True)
    department_id: Mapped[int] = mapped_column(Integer, nullable=False)
    remarks: Mapped[str | None] = mapped_column(Text, nullable=True)
    slack_user_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    slack_display_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    slack_avatar: Mapped[str | None] = mapped_column(String(500), nullable=True)
    slack_is_admin: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    slack_timezone: Mapped[str | None] = mapped_column(String(100), nullable=True)
    slack_team_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    is_slack_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    manager_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    joining_date: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    email_created_date: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    last_working_day: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    email_deletion_date: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    group_emails: Mapped[str | None] = mapped_column(Text, nullable=True)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

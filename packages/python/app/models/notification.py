"""SQLAlchemy model for notifications."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import JSON, BigInteger, Boolean, DateTime, Enum, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.core.enums import NotificationType


def _enum_values(enum_cls: type) -> list[str]:
    return [member.value for member in enum_cls]


class Notification(Base):
    __tablename__ = "notifications"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    userId: Mapped[int] = mapped_column("userId", BigInteger, nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    type: Mapped[str] = mapped_column(
        Enum(NotificationType, values_callable=_enum_values, name="notification_type_enum"),
        nullable=False,
        default=NotificationType.INFO.value,
    )
    category: Mapped[str | None] = mapped_column(String(255), nullable=True)
    isRead: Mapped[bool] = mapped_column("isRead", Boolean, nullable=False, default=False)
    link: Mapped[str | None] = mapped_column(String(255), nullable=True)
    icon: Mapped[str | None] = mapped_column(String(255), nullable=True)
    meta: Mapped[Any | None] = mapped_column("metadata", JSON, nullable=True)
    createdAt: Mapped[datetime] = mapped_column(
        "createdAt", DateTime, nullable=False, server_default=func.now()
    )

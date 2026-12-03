"""SQLAlchemy model for asset_info table."""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import BigInteger, Boolean, Date, DateTime, Integer, Numeric, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class AssetType(Base):
    __tablename__ = "asset_types"

    id: Mapped[int] = mapped_column(
        BigInteger().with_variant(Integer, "sqlite"),
        primary_key=True,
        autoincrement=True,
    )
    user_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now(), onupdate=func.now()
    )


class DeviceConfig(Base):
    __tablename__ = "device_configs"

    id: Mapped[int] = mapped_column(
        BigInteger().with_variant(Integer, "sqlite"),
        primary_key=True,
        autoincrement=True,
    )
    user_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    laptop_company: Mapped[str | None] = mapped_column(String(255), nullable=True)
    model: Mapped[str | None] = mapped_column(String(255), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    configuration: Mapped[str | None] = mapped_column(String(500), nullable=True)
    ram: Mapped[str | None] = mapped_column(String(100), nullable=True)
    storage: Mapped[str | None] = mapped_column(String(100), nullable=True)
    asset_type: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now(), onupdate=func.now()
    )


class AssetInfo(Base):
    __tablename__ = "asset_info"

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
    device_id: Mapped[int] = mapped_column(BigInteger, nullable=False, default=1)
    device_config_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    model: Mapped[str | None] = mapped_column(String(255), nullable=True)
    serial_number: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    box_no: Mapped[str | None] = mapped_column(String(100), nullable=True)
    configuration: Mapped[str | None] = mapped_column(Text, nullable=True)
    assigned_to_employee_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    previous_user_employee_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    purchase_date: Mapped[str | None] = mapped_column(String(255), nullable=True)
    warranty_expiry: Mapped[str | None] = mapped_column(String(255), nullable=True)
    asset_status_enum: Mapped[str] = mapped_column(
        String(50), nullable=False, default="available"
    )
    user_assigned_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    last_return_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    compliance_status: Mapped[str | None] = mapped_column(
        String(50), nullable=True, default="unknown"
    )
    last_sync: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    encryption_status: Mapped[str | None] = mapped_column(
        String(50), nullable=True, default="unknown"
    )
    battery_level: Mapped[int | None] = mapped_column(Integer, nullable=True)
    storage_available: Mapped[str | None] = mapped_column(String(20), nullable=True)
    purchase_cost: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 2), nullable=True, default=Decimal("0.00")
    )
    current_value: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 2), nullable=True, default=Decimal("0.00")
    )
    depreciation_method: Mapped[str | None] = mapped_column(
        String(255), nullable=True, default="STRAIGHT_LINE"
    )
    useful_life_years: Mapped[int | None] = mapped_column(Integer, nullable=True, default=5)
    salvage_value: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 2), nullable=True, default=Decimal("0.00")
    )
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

"""Pydantic schemas for Assets Info."""

from __future__ import annotations

from datetime import date
from typing import Literal

from pydantic import BaseModel, Field

AssetStatus = Literal["available", "in_use", "maintenance", "retired"]
ComplianceStatus = Literal["compliant", "non_compliant", "pending", "unknown", "GOOD"]
EncryptionStatus = Literal["encrypted", "not_encrypted", "unknown", "not_applicable"]
DepreciationMethod = Literal["STRAIGHT_LINE", "DECLINING"]


class AssetInfoCreateSchema(BaseModel):
    companyId: int | None = None
    deviceId: int = 1
    deviceConfigId: int | None = None
    model: str | None = None
    serialNumber: str = Field(min_length=1, max_length=255)
    boxNo: str | None = None
    configuration: str | None = None
    assignedToEmployeeId: int | None = None
    previousUserEmployeeId: int | None = None
    purchaseDate: str | None = None
    warrantyExpiry: str | None = None
    userAssignedDate: date | str | None = None
    lastReturnDate: date | str | None = None
    assetStatusEnum: AssetStatus = "available"
    complianceStatus: ComplianceStatus = "unknown"
    encryptionStatus: EncryptionStatus = "unknown"
    batteryLevel: int | None = Field(default=None, ge=0, le=100)
    storageAvailable: str | None = None
    purchaseCost: float | None = 0.0
    currentValue: float | None = 0.0
    depreciationMethod: DepreciationMethod = "STRAIGHT_LINE"
    usefulLifeYears: int | None = Field(default=5, ge=1, le=50)
    salvageValue: float | None = 0.0


class AssetInfoUpdateSchema(BaseModel):
    companyId: int | None = None
    deviceId: int | None = None
    deviceConfigId: int | None = None
    model: str | None = None
    serialNumber: str | None = None
    boxNo: str | None = None
    configuration: str | None = None
    assignedToEmployeeId: int | None = None
    previousUserEmployeeId: int | None = None
    purchaseDate: str | None = None
    warrantyExpiry: str | None = None
    userAssignedDate: date | str | None = None
    lastReturnDate: date | str | None = None
    assetStatusEnum: AssetStatus | None = None
    complianceStatus: ComplianceStatus | None = None
    encryptionStatus: EncryptionStatus | None = None
    batteryLevel: int | None = Field(default=None, ge=0, le=100)
    storageAvailable: str | None = None
    purchaseCost: float | None = None
    currentValue: float | None = None
    depreciationMethod: DepreciationMethod | None = None
    usefulLifeYears: int | None = Field(default=None, ge=1, le=50)
    salvageValue: float | None = None

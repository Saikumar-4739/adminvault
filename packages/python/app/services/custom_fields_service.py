"""Dynamic Custom Fields definition and value storage service."""

from __future__ import annotations

import json
import re
from typing import Any

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.responses import AppError, global_response
from app.core.security import AuthenticatedUser
from app.models.dynamic import CustomFieldDefinition, CustomFieldValue
from app.schemas.dynamic import (
    CustomFieldCreateSchema,
    CustomFieldUpdateSchema,
    CustomFieldValuesUpsertSchema,
)
from app.services.audit_service import record_audit


def _slugify_key(label: str) -> str:
    slug = re.sub(r"[^a-z0-9_]+", "_", label.strip().lower()).strip("_")
    return slug or "custom_field"


def _field_to_dict(f: CustomFieldDefinition) -> dict[str, Any]:
    return {
        "id": f.id,
        "companyId": f.company_id,
        "entityType": f.entity_type,
        "fieldKey": f.field_key,
        "label": f.label,
        "fieldType": f.field_type,
        "options": f.options or [],
        "placeholder": f.placeholder,
        "defaultValue": f.default_value,
        "isRequired": bool(f.is_required),
        "isActive": bool(f.is_active),
        "sortOrder": f.sort_order,
        "createdAt": f.created_at.isoformat() if f.created_at else None,
        "updatedAt": f.updated_at.isoformat() if f.updated_at else None,
    }


def _decode_value(raw: str | None, field_type: str) -> Any:
    if raw is None:
        return None
    if field_type == "boolean":
        return raw.lower() in {"true", "1", "yes"}
    if field_type == "number":
        try:
            return int(raw) if "." not in raw else float(raw)
        except ValueError:
            return raw
    return raw


def _encode_value(value: Any) -> str | None:
    if value is None:
        return None
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (dict, list)):
        return json.dumps(value)
    return str(value)


class CustomFieldsService:
    """Service layer for dynamic entity custom field definitions & values."""

    async def list_definitions(
        self,
        db: AsyncSession,
        *,
        company_id: int,
        entity_type: str | None = None,
        include_inactive: bool = False,
    ) -> dict[str, Any]:
        filters = [CustomFieldDefinition.company_id == company_id]
        if entity_type:
            filters.append(CustomFieldDefinition.entity_type == entity_type)
        if not include_inactive:
            filters.append(CustomFieldDefinition.is_active.is_(True))

        rows = (
            await db.execute(
                select(CustomFieldDefinition)
                .where(*filters)
                .order_by(CustomFieldDefinition.sort_order.asc(), CustomFieldDefinition.id.asc())
            )
        ).scalars().all()
        return global_response(
            True, 0, "Custom fields retrieved", [_field_to_dict(r) for r in rows]
        )

    async def create_definition(
        self,
        db: AsyncSession,
        req: CustomFieldCreateSchema,
        actor: AuthenticatedUser,
    ) -> dict[str, Any]:
        company_id = req.companyId or actor.companyId or 1
        field_key = _slugify_key(req.fieldKey or req.label)

        existing = await db.scalar(
            select(CustomFieldDefinition).where(
                CustomFieldDefinition.company_id == company_id,
                CustomFieldDefinition.entity_type == req.entityType,
                CustomFieldDefinition.field_key == field_key,
            )
        )
        if existing:
            raise AppError(
                0,
                f"A field with key '{field_key}' already exists for {req.entityType}",
            )

        definition = CustomFieldDefinition(
            company_id=company_id,
            entity_type=req.entityType,
            field_key=field_key,
            label=req.label.strip(),
            field_type=req.fieldType,
            options=req.options or [],
            placeholder=req.placeholder,
            default_value=req.defaultValue,
            is_required=req.isRequired,
            is_active=req.isActive,
            sort_order=req.sortOrder,
        )
        db.add(definition)
        await db.commit()
        await db.refresh(definition)

        await record_audit(
            db,
            action="CREATE_CUSTOM_FIELD",
            module="custom-fields",
            company_id=company_id,
            user_id=actor.userId,
            user_email=actor.email,
            entity_type=req.entityType,
            entity_id=definition.id,
            details={"fieldKey": field_key, "label": definition.label, "type": req.fieldType},
        )
        return global_response(
            True, 0, "Custom field created successfully", _field_to_dict(definition)
        )

    async def update_definition(
        self,
        db: AsyncSession,
        field_id: int,
        req: CustomFieldUpdateSchema,
        actor: AuthenticatedUser,
    ) -> dict[str, Any]:
        definition = await db.scalar(
            select(CustomFieldDefinition).where(CustomFieldDefinition.id == field_id)
        )
        if not definition:
            raise AppError(0, "Custom field not found")

        if req.label is not None:
            definition.label = req.label.strip()
        if req.fieldType is not None:
            definition.field_type = req.fieldType
        if req.options is not None:
            definition.options = req.options
        if req.placeholder is not None:
            definition.placeholder = req.placeholder
        if req.defaultValue is not None:
            definition.default_value = req.defaultValue
        if req.isRequired is not None:
            definition.is_required = req.isRequired
        if req.isActive is not None:
            definition.is_active = req.isActive
        if req.sortOrder is not None:
            definition.sort_order = req.sortOrder

        await db.commit()
        await db.refresh(definition)

        await record_audit(
            db,
            action="UPDATE_CUSTOM_FIELD",
            module="custom-fields",
            company_id=definition.company_id,
            user_id=actor.userId,
            user_email=actor.email,
            entity_type=definition.entity_type,
            entity_id=definition.id,
            details={"fieldKey": definition.field_key, "label": definition.label},
        )
        return global_response(
            True, 0, "Custom field updated successfully", _field_to_dict(definition)
        )

    async def delete_definition(
        self, db: AsyncSession, field_id: int, actor: AuthenticatedUser
    ) -> dict[str, Any]:
        definition = await db.scalar(
            select(CustomFieldDefinition).where(CustomFieldDefinition.id == field_id)
        )
        if not definition:
            raise AppError(0, "Custom field not found")

        entity_type = definition.entity_type
        field_key = definition.field_key
        company_id = definition.company_id

        await db.execute(
            delete(CustomFieldValue).where(CustomFieldValue.field_id == field_id)
        )
        await db.execute(
            delete(CustomFieldDefinition).where(CustomFieldDefinition.id == field_id)
        )
        await db.commit()

        await record_audit(
            db,
            action="DELETE_CUSTOM_FIELD",
            module="custom-fields",
            company_id=company_id,
            user_id=actor.userId,
            user_email=actor.email,
            entity_type=entity_type,
            entity_id=field_id,
            details={"fieldKey": field_key},
        )
        return global_response(True, 0, "Custom field deleted successfully")

    async def get_values(
        self,
        db: AsyncSession,
        *,
        company_id: int,
        entity_type: str,
        record_id: str,
    ) -> dict[str, Any]:
        defs = (
            await db.execute(
                select(CustomFieldDefinition).where(
                    CustomFieldDefinition.company_id == company_id,
                    CustomFieldDefinition.entity_type == entity_type,
                )
            )
        ).scalars().all()
        defs_by_id = {d.id: d for d in defs}

        vals = (
            await db.execute(
                select(CustomFieldValue).where(
                    CustomFieldValue.entity_type == entity_type,
                    CustomFieldValue.record_id == str(record_id),
                )
            )
        ).scalars().all()

        result: dict[str, Any] = {}
        for v in vals:
            defn = defs_by_id.get(v.field_id)
            if defn:
                result[defn.field_key] = _decode_value(v.value, defn.field_type)

        return global_response(True, 0, "Custom field values retrieved", result)

    async def upsert_values(
        self,
        db: AsyncSession,
        req: CustomFieldValuesUpsertSchema,
        actor: AuthenticatedUser,
    ) -> dict[str, Any]:
        company_id = req.companyId or actor.companyId or 1
        record_id_str = str(req.recordId)

        defs = (
            await db.execute(
                select(CustomFieldDefinition).where(
                    CustomFieldDefinition.company_id == company_id,
                    CustomFieldDefinition.entity_type == req.entityType,
                )
            )
        ).scalars().all()
        defs_by_key = {d.field_key: d for d in defs}

        existing_rows = (
            await db.execute(
                select(CustomFieldValue).where(
                    CustomFieldValue.entity_type == req.entityType,
                    CustomFieldValue.record_id == record_id_str,
                )
            )
        ).scalars().all()
        existing_by_field_id = {r.field_id: r for r in existing_rows}

        saved_keys: list[str] = []
        for field_key, raw_val in req.values.items():
            defn = defs_by_key.get(field_key)
            if not defn:
                continue
            encoded = _encode_value(raw_val)
            if defn.id in existing_by_field_id:
                existing_by_field_id[defn.id].value = encoded
            else:
                db.add(
                    CustomFieldValue(
                        company_id=company_id,
                        entity_type=req.entityType,
                        record_id=record_id_str,
                        field_id=defn.id,
                        value=encoded,
                    )
                )
            saved_keys.append(field_key)

        await db.commit()

        await record_audit(
            db,
            action="SAVE_CUSTOM_FIELD_VALUES",
            module="custom-fields",
            company_id=company_id,
            user_id=actor.userId,
            user_email=actor.email,
            entity_type=req.entityType,
            entity_id=record_id_str,
            details={"fieldsUpdated": saved_keys},
        )
        return global_response(True, 0, "Custom field values saved", req.values)

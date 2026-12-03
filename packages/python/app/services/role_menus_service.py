"""Dynamic Role & Menu Permissions service replacing static menu config."""

from __future__ import annotations

import copy
from typing import Any

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.enums import UserRoleEnum
from app.core.responses import AppError, global_response
from app.core.security import AuthenticatedUser
from app.models.dynamic import RoleMenuConfig
from app.services.audit_service import record_audit
from app.sockets.gateway import sio

DEFAULT_MENUS: list[dict[str, Any]] = [
    {
        "key": "main",
        "label": "Workspace",
        "icon": "LayoutGrid",
        "roles": [
            UserRoleEnum.ADMIN.value,
            UserRoleEnum.SUPER_ADMIN.value,
            UserRoleEnum.SUPPORT_ADMIN.value,
            UserRoleEnum.SITE_ADMIN.value,
        ],
        "children": [
            {
                "key": "masters",
                "label": "Masters",
                "icon": "Settings2",
                "roles": [
                    UserRoleEnum.ADMIN.value,
                    UserRoleEnum.SUPER_ADMIN.value,
                    UserRoleEnum.SITE_ADMIN.value,
                ],
            },
            {
                "key": "custom-fields",
                "label": "Custom Fields",
                "icon": "SlidersHorizontal",
                "roles": [
                    UserRoleEnum.ADMIN.value,
                    UserRoleEnum.SUPER_ADMIN.value,
                    UserRoleEnum.SITE_ADMIN.value,
                ],
            },
            {
                "key": "reports",
                "label": "Reports",
                "icon": "BarChart3",
                "roles": [
                    UserRoleEnum.ADMIN.value,
                    UserRoleEnum.SUPER_ADMIN.value,
                    UserRoleEnum.SUPPORT_ADMIN.value,
                    UserRoleEnum.SITE_ADMIN.value,
                ],
            },
            {
                "key": "automation",
                "label": "Automation & AI",
                "icon": "Sparkles",
                "roles": [
                    UserRoleEnum.ADMIN.value,
                    UserRoleEnum.SUPER_ADMIN.value,
                    UserRoleEnum.SUPPORT_ADMIN.value,
                    UserRoleEnum.SITE_ADMIN.value,
                ],
            },
        ],
    },
    {
        "key": "directory",
        "label": "Directory",
        "icon": "Users",
        "roles": [
            UserRoleEnum.ADMIN.value,
            UserRoleEnum.SUPER_ADMIN.value,
            UserRoleEnum.MANAGER.value,
            UserRoleEnum.SUPPORT_ADMIN.value,
            UserRoleEnum.SITE_ADMIN.value,
        ],
        "children": [
            {
                "key": "employees",
                "label": "Employees",
                "icon": "Contact",
                "roles": [
                    UserRoleEnum.ADMIN.value,
                    UserRoleEnum.SUPER_ADMIN.value,
                    UserRoleEnum.SUPPORT_ADMIN.value,
                    UserRoleEnum.SITE_ADMIN.value,
                ],
            },
            {
                "key": "assets-info",
                "label": "Assets Info",
                "icon": "Package",
                "roles": [
                    UserRoleEnum.ADMIN.value,
                    UserRoleEnum.SUPER_ADMIN.value,
                    UserRoleEnum.MANAGER.value,
                    UserRoleEnum.SUPPORT_ADMIN.value,
                    UserRoleEnum.SITE_ADMIN.value,
                ],
            },
        ],
    },
    {
        "key": "itam",
        "label": "IT Assets",
        "icon": "Laptop",
        "roles": [
            UserRoleEnum.ADMIN.value,
            UserRoleEnum.SUPER_ADMIN.value,
            UserRoleEnum.SITE_ADMIN.value,
        ],
        "children": [
            {
                "key": "assets",
                "label": "Hardware Assets",
                "icon": "Monitor",
                "roles": [
                    UserRoleEnum.ADMIN.value,
                    UserRoleEnum.SUPER_ADMIN.value,
                    UserRoleEnum.SITE_ADMIN.value,
                ],
            },
            {
                "key": "licenses",
                "label": "Software Licenses",
                "icon": "Key",
                "roles": [
                    UserRoleEnum.ADMIN.value,
                    UserRoleEnum.SUPER_ADMIN.value,
                    UserRoleEnum.SITE_ADMIN.value,
                ],
            },
            {
                "key": "saas-esg",
                "label": "SaaS & ESG Spend",
                "icon": "Leaf",
                "roles": [
                    UserRoleEnum.ADMIN.value,
                    UserRoleEnum.SUPER_ADMIN.value,
                    UserRoleEnum.SITE_ADMIN.value,
                ],
            },
        ],
    },
    {
        "key": "security",
        "label": "Security & Access",
        "icon": "Shield",
        "roles": [
            UserRoleEnum.ADMIN.value,
            UserRoleEnum.SUPER_ADMIN.value,
            UserRoleEnum.SITE_ADMIN.value,
        ],
        "children": [
            {
                "key": "users-management",
                "label": "Authentication",
                "icon": "UserCheck",
                "roles": [
                    UserRoleEnum.ADMIN.value,
                    UserRoleEnum.SUPER_ADMIN.value,
                    UserRoleEnum.SITE_ADMIN.value,
                ],
            },
            {
                "key": "role-permissions",
                "label": "Role & Menu Studio",
                "icon": "ShieldCheck",
                "roles": [
                    UserRoleEnum.ADMIN.value,
                    UserRoleEnum.SUPER_ADMIN.value,
                    UserRoleEnum.SITE_ADMIN.value,
                ],
            },
            {
                "key": "activity-logs",
                "label": "Live Activity Logs",
                "icon": "Activity",
                "roles": [
                    UserRoleEnum.ADMIN.value,
                    UserRoleEnum.SUPER_ADMIN.value,
                    UserRoleEnum.SUPPORT_ADMIN.value,
                    UserRoleEnum.SITE_ADMIN.value,
                ],
            },
            {
                "key": "security-center",
                "label": "Security Center",
                "icon": "ShieldAlert",
                "roles": [
                    UserRoleEnum.ADMIN.value,
                    UserRoleEnum.SUPER_ADMIN.value,
                    UserRoleEnum.SITE_ADMIN.value,
                ],
            },
            {
                "key": "tenant-admin",
                "label": "Tenant & APIs",
                "icon": "Globe",
                "roles": [
                    UserRoleEnum.ADMIN.value,
                    UserRoleEnum.SUPER_ADMIN.value,
                    UserRoleEnum.SITE_ADMIN.value,
                ],
            },
        ],
    },
    {
        "key": "support",
        "label": "Helpdesk",
        "icon": "HelpCircle",
        "roles": [r.value for r in UserRoleEnum],
        "children": [
            {
                "key": "tickets",
                "label": "Service Board (Jira)",
                "icon": "Ticket",
                "roles": [r.value for r in UserRoleEnum],
            },
            {
                "key": "create-ticket",
                "label": "Create Issue",
                "icon": "PlusCircle",
                "roles": [r.value for r in UserRoleEnum],
            },
            {
                "key": "knowledge-base",
                "label": "Help Center",
                "icon": "BookOpen",
                "roles": [r.value for r in UserRoleEnum],
            },
        ],
    },
]


def build_default_menus_for_role(role: str) -> list[dict[str, Any]]:
    """Build default role-filtered menu tree with CRUD permissions."""
    if role in {UserRoleEnum.SUPER_ADMIN.value, UserRoleEnum.SITE_ADMIN.value}:
        super_perms = {
            "create": True,
            "read": True,
            "update": True,
            "delete": True,
            "scopes": ["*"],
        }
        result: list[dict[str, Any]] = []
        for menu in DEFAULT_MENUS:
            item = {
                **copy.deepcopy(menu),
                "permissions": copy.deepcopy(super_perms),
                "children": [
                    {**copy.deepcopy(child), "permissions": copy.deepcopy(super_perms)}
                    for child in menu.get("children", [])
                ],
            }
            result.append(item)
        return result

    full_perms = {"create": True, "read": True, "update": True, "delete": True}
    readonly_perms = {"create": False, "read": True, "update": False, "delete": False}

    def _filter(menus: list[dict[str, Any]]) -> list[dict[str, Any]]:
        filtered: list[dict[str, Any]] = []
        for menu in menus:
            if role not in menu.get("roles", []):
                continue
            perms = full_perms if role == UserRoleEnum.ADMIN.value else readonly_perms
            entry = {**copy.deepcopy(menu), "permissions": copy.deepcopy(perms)}
            if "children" in menu and menu["children"] is not None:
                entry["children"] = _filter(menu["children"])
            filtered.append(entry)
        return filtered

    return _filter(DEFAULT_MENUS)


async def get_effective_menus_for_role(db: AsyncSession, role: str) -> list[dict[str, Any]]:
    """Return DB-customized menus for a role if present, otherwise default menus."""
    custom = await db.scalar(select(RoleMenuConfig).where(RoleMenuConfig.role == role))
    if custom and isinstance(custom.menus, list):
        return custom.menus
    return build_default_menus_for_role(role)


class RoleMenusService:
    """Service layer for dynamic role menu & permission management."""

    def get_catalog(self) -> list[dict[str, Any]]:
        return copy.deepcopy(DEFAULT_MENUS)

    async def get_all_role_menus(self, db: AsyncSession) -> dict[str, Any]:
        saved_rows = (await db.execute(select(RoleMenuConfig))).scalars().all()
        saved_by_role = {row.role: row for row in saved_rows}

        roles_data: list[dict[str, Any]] = []
        for role_enum in UserRoleEnum:
            role = role_enum.value
            saved = saved_by_role.get(role)
            roles_data.append(
                {
                    "role": role,
                    "isCustomized": saved is not None,
                    "updatedBy": saved.updated_by if saved else None,
                    "updatedAt": saved.updated_at.isoformat() if saved and saved.updated_at else None,
                    "menus": saved.menus if saved else build_default_menus_for_role(role),
                }
            )

        return global_response(
            True,
            0,
            "Role menus retrieved",
            {"roles": roles_data, "catalog": self.get_catalog()},
        )

    async def get_role_menu(self, db: AsyncSession, role: str) -> dict[str, Any]:
        if role not in {r.value for r in UserRoleEnum}:
            raise AppError(0, f"Invalid role: {role}")
        saved = await db.scalar(select(RoleMenuConfig).where(RoleMenuConfig.role == role))
        menus = saved.menus if saved else build_default_menus_for_role(role)
        return global_response(
            True,
            0,
            "Role menu retrieved",
            {"role": role, "isCustomized": saved is not None, "menus": menus},
        )

    async def update_role_menus(
        self,
        db: AsyncSession,
        role: str,
        menus: list[dict[str, Any]],
        actor: AuthenticatedUser,
    ) -> dict[str, Any]:
        if role not in {r.value for r in UserRoleEnum}:
            raise AppError(0, f"Invalid role: {role}")

        existing = await db.scalar(select(RoleMenuConfig).where(RoleMenuConfig.role == role))
        if existing:
            existing.menus = menus
            existing.updated_by = actor.email
        else:
            db.add(
                RoleMenuConfig(
                    role=role,
                    menus=menus,
                    updated_by=actor.email,
                )
            )
        await db.commit()

        await record_audit(
            db,
            action="UPDATE_ROLE_MENUS",
            module="role-permissions",
            company_id=actor.companyId,
            user_id=actor.userId,
            user_email=actor.email,
            entity_type="role",
            entity_id=role,
            details={"menuGroups": len(menus)},
        )

        try:
            await sio.emit(
                "role_menus:updated",
                {"role": role, "menus": menus},
                namespace="/ws",
            )
        except Exception:  # pragma: no cover
            pass

        return global_response(
            True,
            0,
            f"Menus & permissions updated for role '{role}'",
            {"role": role, "isCustomized": True, "menus": menus},
        )

    async def reset_role_menus(
        self, db: AsyncSession, role: str, actor: AuthenticatedUser
    ) -> dict[str, Any]:
        if role not in {r.value for r in UserRoleEnum}:
            raise AppError(0, f"Invalid role: {role}")

        await db.execute(delete(RoleMenuConfig).where(RoleMenuConfig.role == role))
        await db.commit()

        default_menus = build_default_menus_for_role(role)
        await record_audit(
            db,
            action="RESET_ROLE_MENUS",
            module="role-permissions",
            company_id=actor.companyId,
            user_id=actor.userId,
            user_email=actor.email,
            entity_type="role",
            entity_id=role,
        )
        return global_response(
            True,
            0,
            f"Menus reset to defaults for role '{role}'",
            {"role": role, "isCustomized": False, "menus": default_menus},
        )

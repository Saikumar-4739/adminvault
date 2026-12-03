"""Tests for dynamic custom fields, role menus, and audit logs."""

from __future__ import annotations

import hashlib

from httpx import AsyncClient


async def _register_and_login(
    client: AsyncClient, email: str, role: str = "super_admin"
) -> dict[str, str]:
    pw = hashlib.sha256(b"Admin123!").hexdigest()
    await client.post(
        "/api/auth-users/registerUser",
        json={
            "fullName": f"{role} User",
            "companyId": 1,
            "email": email,
            "password": pw,
            "role": role,
        },
    )
    login = await client.post(
        "/api/auth-users/loginUser",
        json={"email": email, "password": pw},
    )
    return {"Authorization": f"Bearer {login.json()['accessToken']}"}


async def test_custom_fields_lifecycle(client: AsyncClient) -> None:
    headers = await _register_and_login(client, "cf_admin@example.com", "super_admin")

    # Create select custom field for assets
    create_resp = await client.post(
        "/api/custom-fields/definitions",
        headers=headers,
        json={
            "entityType": "assets",
            "label": "Cost Center",
            "fieldType": "select",
            "options": ["Engineering", "IT", "Finance"],
            "isRequired": True,
        },
    )
    assert create_resp.status_code == 200
    body = create_resp.json()
    assert body["status"] is True
    field_id = body["data"]["id"]
    assert body["data"]["fieldKey"] == "cost_center"

    # List definitions
    list_resp = await client.get(
        "/api/custom-fields/definitions?entityType=assets", headers=headers
    )
    assert list_resp.status_code == 200
    assert len(list_resp.json()["data"]) == 1

    # Save values for recordId=42
    save_resp = await client.post(
        "/api/custom-fields/values",
        headers=headers,
        json={
            "entityType": "assets",
            "recordId": 42,
            "values": {"cost_center": "Engineering"},
        },
    )
    assert save_resp.json()["status"] is True

    get_vals = await client.get(
        "/api/custom-fields/values?entityType=assets&recordId=42", headers=headers
    )
    assert get_vals.json()["data"] == {"cost_center": "Engineering"}

    # Update definition
    upd_resp = await client.put(
        f"/api/custom-fields/definitions/{field_id}",
        headers=headers,
        json={"label": "Department Cost Center", "isActive": True},
    )
    assert upd_resp.json()["data"]["label"] == "Department Cost Center"

    # Delete definition
    del_resp = await client.delete(
        f"/api/custom-fields/definitions/{field_id}", headers=headers
    )
    assert del_resp.json()["status"] is True


async def test_role_menus_customization_and_reset(client: AsyncClient) -> None:
    admin_headers = await _register_and_login(client, "rm_admin@example.com", "super_admin")
    mgr_headers = await _register_and_login(client, "rm_mgr@example.com", "manager")

    all_resp = await client.get("/api/role-menus", headers=admin_headers)
    assert all_resp.status_code == 200
    assert all_resp.json()["status"] is True
    roles_list = all_resp.json()["data"]["roles"]
    assert any(r["role"] == "manager" for r in roles_list)

    custom_menus = [
        {
            "key": "custom-group",
            "label": "Custom Ops",
            "icon": "LayoutGrid",
            "roles": ["manager"],
            "permissions": {"create": True, "read": True, "update": True, "delete": False},
            "children": [
                {
                    "key": "activity-logs",
                    "label": "Live Activity Logs",
                    "icon": "Activity",
                    "roles": ["manager"],
                    "permissions": {"create": False, "read": True, "update": False, "delete": False},
                }
            ],
        }
    ]
    put_resp = await client.put(
        "/api/role-menus/manager",
        headers=admin_headers,
        json={"menus": custom_menus},
    )
    assert put_resp.json()["status"] is True

    # Manager getMe now receives dynamic custom menus from DB
    mgr_me = await client.get("/api/auth-users/getMe", headers=mgr_headers)
    assert mgr_me.json()["menus"][0]["key"] == "custom-group"

    # Non-admin user cannot modify role menus (403)
    forbidden = await client.put(
        "/api/role-menus/manager",
        headers=mgr_headers,
        json={"menus": []},
    )
    assert forbidden.status_code == 403

    # Reset back to defaults
    reset_resp = await client.post("/api/role-menus/manager/reset", headers=admin_headers)
    assert reset_resp.json()["status"] is True
    assert reset_resp.json()["data"]["isCustomized"] is False


async def test_audit_logs(client: AsyncClient) -> None:
    headers = await _register_and_login(client, "dyn_admin@example.com", "super_admin")

    # Record a custom audit event
    post_audit = await client.post(
        "/api/audit-logs",
        headers=headers,
        json={
            "action": "EXPORT_REPORT",
            "module": "reports",
            "entityType": "asset_inventory",
            "entityId": "inv-1",
            "details": {"format": "csv"},
        },
    )
    assert post_audit.status_code == 200
    assert post_audit.json()["status"] is True

    logs_resp = await client.get("/api/audit-logs?limit=20", headers=headers)
    assert logs_resp.status_code == 200
    items = logs_resp.json()["data"]["items"]
    assert any(item["action"] == "EXPORT_REPORT" for item in items)
    assert any(item["action"] == "LOGIN_USER" for item in items)

    stats_resp = await client.get("/api/audit-logs/stats", headers=headers)
    assert stats_resp.json()["data"]["total"] >= 2

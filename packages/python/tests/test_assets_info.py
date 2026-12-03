"""Tests for Assets Info endpoints and Directory menu inclusion."""

from __future__ import annotations

import hashlib

from httpx import AsyncClient


async def _auth_headers(client: AsyncClient) -> dict[str, str]:
    pw = hashlib.sha256(b"Admin123!").hexdigest()
    await client.post(
        "/api/auth-users/registerUser",
        json={
            "fullName": "Asset Admin",
            "companyId": 1,
            "email": "asset_admin@example.com",
            "password": pw,
            "role": "super_admin",
        },
    )
    login = await client.post(
        "/api/auth-users/loginUser",
        json={"email": "asset_admin@example.com", "password": pw},
    )
    return {"Authorization": f"Bearer {login.json()['accessToken']}"}


async def test_assets_info_menu_and_crud(client: AsyncClient) -> None:
    headers = await _auth_headers(client)

    # Verify Assets Info appears under Directory menu
    me_resp = await client.get("/api/auth-users/getMe", headers=headers)
    menus = me_resp.json()["menus"]
    directory = next(m for m in menus if m["key"] == "directory")
    assert any(c["key"] == "assets-info" and c["label"] == "Assets Info" for c in directory["children"])

    # Lookups
    lookups_resp = await client.get("/api/assets-info/lookups", headers=headers)
    assert lookups_resp.status_code == 200
    assert "companies" in lookups_resp.json()["data"]

    # Create asset
    create_resp = await client.post(
        "/api/assets-info",
        headers=headers,
        json={
            "companyId": 1,
            "deviceId": 1,
            "model": "MacBook Pro 16",
            "serialNumber": "SN-MBP-001",
            "assetStatusEnum": "in_use",
            "complianceStatus": "compliant",
            "encryptionStatus": "encrypted",
            "batteryLevel": 96,
            "storageAvailable": "512 GB",
            "purchaseDate": "2025-01-15",
            "warrantyExpiry": "2028-01-15",
            "userAssignedDate": "2025-02-01",
            "configuration": "M3 Max, 36GB RAM, 1TB SSD",
            "purchaseCost": 3299.0,
            "depreciationMethod": "STRAIGHT_LINE",
            "usefulLifeYears": 5,
            "salvageValue": 400.0,
        },
    )
    assert create_resp.status_code == 200
    assert create_resp.json()["status"] is True
    asset_id = create_resp.json()["data"]["id"]

    # Duplicate serial number fails cleanly
    dup_resp = await client.post(
        "/api/assets-info",
        headers=headers,
        json={"model": "Dup", "serialNumber": "SN-MBP-001"},
    )
    assert dup_resp.json()["status"] is False

    # List & search
    list_resp = await client.get("/api/assets-info?search=MacBook", headers=headers)
    assert len(list_resp.json()["data"]) == 1

    # Stats
    stats_resp = await client.get("/api/assets-info/stats", headers=headers)
    assert stats_resp.json()["data"]["total"] == 1
    assert stats_resp.json()["data"]["inUse"] == 1
    assert stats_resp.json()["data"]["encrypted"] == 1

    # Get single
    one_resp = await client.get(f"/api/assets-info/{asset_id}", headers=headers)
    assert one_resp.json()["data"]["serialNumber"] == "SN-MBP-001"

    # Update
    upd_resp = await client.put(
        f"/api/assets-info/{asset_id}",
        headers=headers,
        json={"assetStatusEnum": "maintenance"},
    )
    assert upd_resp.json()["data"]["assetStatusEnum"] == "maintenance"

    # Soft delete
    del_resp = await client.delete(f"/api/assets-info/{asset_id}", headers=headers)
    assert del_resp.json()["status"] is True

    after_del = await client.get("/api/assets-info", headers=headers)
    assert len(after_del.json()["data"]) == 0

"""Tests for IAM, multi-tenant, compliance, integrations, workflows, AI triage, SaaS & ESG."""

from __future__ import annotations

import hashlib
import time

from httpx import AsyncClient

from app.services.iam_service import _totp_code


async def _register_and_login(
    client: AsyncClient, email: str, role: str = "super_admin"
) -> tuple[dict[str, str], int]:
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
    data = login.json()
    return {"Authorization": f"Bearer {data['accessToken']}"}, data["userInfo"]["id"]


async def test_iam_suspend_force_logout_sessions_and_mfa(client: AsyncClient) -> None:
    admin_headers, _ = await _register_and_login(client, "sec_admin@example.com", "super_admin")
    _, target_id = await _register_and_login(client, "sec_user@example.com", "user")

    # Active sessions list includes both users
    sessions_resp = await client.get("/api/iam/sessions", headers=admin_headers)
    assert sessions_resp.status_code == 200
    assert len(sessions_resp.json()["data"]) >= 2

    # Suspend user
    susp_resp = await client.post(
        f"/api/iam/users/{target_id}/status",
        headers=admin_headers,
        json={"status": False},
    )
    assert susp_resp.json()["status"] is True

    # Suspended user cannot log in
    blocked_login = await client.post(
        "/api/auth-users/loginUser",
        json={
            "email": "sec_user@example.com",
            "password": hashlib.sha256(b"Admin123!").hexdigest(),
        },
    )
    assert blocked_login.json()["status"] is False
    assert "suspended" in blocked_login.json()["message"].lower()

    # Reactivate + force logout
    await client.post(
        f"/api/iam/users/{target_id}/status",
        headers=admin_headers,
        json={"status": True},
    )
    fl_resp = await client.post(
        f"/api/iam/users/{target_id}/force-logout", headers=admin_headers
    )
    assert fl_resp.json()["status"] is True

    # TOTP MFA setup + verify + disable
    setup_resp = await client.post("/api/iam/mfa/setup", headers=admin_headers)
    secret = setup_resp.json()["data"]["secret"]
    code = _totp_code(secret, int(time.time() // 30))

    verify_resp = await client.post(
        "/api/iam/mfa/verify", headers=admin_headers, json={"code": code}
    )
    assert verify_resp.json()["status"] is True

    status_resp = await client.get("/api/iam/mfa/status", headers=admin_headers)
    assert status_resp.json()["data"]["isEnabled"] is True

    dis_resp = await client.post("/api/iam/mfa/disable", headers=admin_headers)
    assert dis_resp.json()["status"] is True


async def test_tenants_compliance_and_integrations(client: AsyncClient) -> None:
    headers, _ = await _register_and_login(client, "ten_admin@example.com", "super_admin")

    # Tenant settings update
    upd_resp = await client.put(
        "/api/tenants/settings",
        headers=headers,
        json={
            "timezone": "America/New_York",
            "language": "en",
            "currency": "USD",
            "requireMfa": True,
            "retentionDays": 730,
        },
    )
    assert upd_resp.json()["status"] is True
    assert upd_resp.json()["data"]["requireMfa"] is True

    # Cross-tenant overview + compliance report
    ov_resp = await client.get("/api/tenants/overview", headers=headers)
    assert ov_resp.json()["status"] is True

    comp_resp = await client.get("/api/tenants/compliance-report", headers=headers)
    assert comp_resp.json()["status"] is True
    assert len(comp_resp.json()["data"]["controls"]) == 4

    # API Keys
    ak_create = await client.post(
        "/api/integrations/api-keys",
        headers=headers,
        json={"name": "SIEM Connector", "scopes": ["read:audit"]},
    )
    assert ak_create.json()["status"] is True
    assert ak_create.json()["data"]["plainKey"].startswith("av_live_")
    ak_id = ak_create.json()["data"]["id"]

    ak_list = await client.get("/api/integrations/api-keys", headers=headers)
    assert len(ak_list.json()["data"]) == 1

    ak_del = await client.delete(f"/api/integrations/api-keys/{ak_id}", headers=headers)
    assert ak_del.json()["status"] is True

    # Webhooks
    wh_create = await client.post(
        "/api/integrations/webhooks",
        headers=headers,
        json={"name": "Slack Hook", "url": "https://example.invalid/hook", "events": ["audit:created"]},
    )
    assert wh_create.json()["status"] is True
    wh_id = wh_create.json()["data"]["id"]

    wh_del = await client.delete(f"/api/integrations/webhooks/{wh_id}", headers=headers)
    assert wh_del.json()["status"] is True


async def test_workflows_jit_ai_saas_and_esg(client: AsyncClient) -> None:
    headers, _ = await _register_and_login(client, "ops_admin@example.com", "super_admin")

    # Automation recipe
    rec_create = await client.post(
        "/api/workflows/recipes",
        headers=headers,
        json={
            "name": "Alert on Unencrypted Asset",
            "triggerEvent": "asset.created",
            "actionType": "send_notification",
        },
    )
    rec_id = rec_create.json()["data"]["id"]
    trig_resp = await client.post(
        f"/api/workflows/recipes/{rec_id}/trigger", headers=headers
    )
    assert trig_resp.json()["data"]["runCount"] == 1

    # Onboarding checklist
    chk_create = await client.post(
        "/api/workflows/checklists",
        headers=headers,
        json={
            "employeeName": "New Hire",
            "employeeEmail": "hire@example.com",
            "checklistType": "onboarding",
        },
    )
    chk_id = chk_create.json()["data"]["id"]
    tasks = chk_create.json()["data"]["tasks"]
    for t in tasks:
        t["completed"] = True
    chk_upd = await client.put(
        f"/api/workflows/checklists/{chk_id}",
        headers=headers,
        json={"tasks": tasks},
    )
    assert chk_upd.json()["data"]["status"] == "completed"

    # JIT Access
    jit_req = await client.post(
        "/api/workflows/jit",
        headers=headers,
        json={"requestedRole": "super_admin", "reason": "Emergency patch", "durationMinutes": 60},
    )
    jit_id = jit_req.json()["data"]["id"]
    jit_app = await client.post(f"/api/workflows/jit/{jit_id}/approve", headers=headers)
    assert jit_app.json()["data"]["status"] == "approved"

    # AI Triage & NL Search
    triage = await client.post(
        "/api/intelligence/triage-ticket",
        headers=headers,
        json={"subject": "Urgent VPN outage", "description": "Cannot connect to corporate firewall"},
    )
    assert triage.json()["data"]["recommendedCategory"] == "NETWORK"
    assert triage.json()["data"]["recommendedPriority"] == "URGENT"

    nl = await client.post(
        "/api/intelligence/nl-search",
        headers=headers,
        json={"query": "encrypted assets"},
    )
    assert nl.json()["status"] is True

    # SaaS & ESG
    await client.post(
        "/api/intelligence/saas",
        headers=headers,
        json={
            "appName": "Shadow AI Tool",
            "vendor": "Unknown",
            "seatsPurchased": 10,
            "seatsUsed": 3,
            "monthlyCost": 200.0,
            "isApproved": False,
        },
    )
    saas_list = await client.get("/api/intelligence/saas", headers=headers)
    assert saas_list.json()["data"]["summary"]["shadowItCount"] == 1
    assert saas_list.json()["data"]["summary"]["unusedSeats"] == 7

    await client.post(
        "/api/intelligence/esg",
        headers=headers,
        json={"assetModel": "Dell Latitude", "annualKwh": 50.0, "eolStatus": "recycled"},
    )
    esg_list = await client.get("/api/intelligence/esg", headers=headers)
    assert esg_list.json()["data"]["summary"]["totalCarbonKgCo2"] == 20.0
    assert esg_list.json()["data"]["summary"]["recycledOrRefurbished"] == 1

"""Tests for Jira-style Helpdesk Service Management (/api/tickets)."""

from __future__ import annotations

import hashlib

from httpx import AsyncClient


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


async def test_jira_helpdesk_full_lifecycle(client: AsyncClient) -> None:
    admin_headers, admin_id = await _register_and_login(client, "jira_admin@example.com", "super_admin")
    user_headers, _ = await _register_and_login(client, "jira_emp@example.com", "user")

    # Create Jira-style issue with AI Auto-Triage + Checklist
    create_resp = await client.post(
        "/api/tickets",
        headers=user_headers,
        json={
            "subject": "VPN outage production down",
            "description": "WiFi and corporate DNS gateway offline since morning",
            "issueType": "incident",
            "projectKey": "IT",
            "storyPoints": 5,
            "labels": ["vpn", "p1"],
            "sprintName": "Sprint 14",
            "epicName": "Infrastructure Reliability",
            "checklist": [{"id": "c1", "title": "Check gateway certs", "done": False}],
            "autoTriage": True,
        },
    )
    assert create_resp.status_code == 200
    created = create_resp.json()["data"]
    ticket_id = created["id"]
    assert created["ticketCode"] == f"IT-{ticket_id}"
    assert created["issueType"] == "incident"
    assert created["category"] == "network"
    assert created["priority"] == "urgent"
    assert created["storyPoints"] == 5
    assert created["labels"] == ["vpn", "p1"]

    # Board listing shows item under 'open' column
    board_resp = await client.get("/api/tickets/board", headers=admin_headers)
    assert board_resp.status_code == 200
    board = board_resp.json()["data"]
    assert board["summary"]["open"] >= 1
    assert any(i["id"] == ticket_id for i in board["columns"]["open"])

    # Assign & update inline fields
    upd_resp = await client.put(
        f"/api/tickets/{ticket_id}",
        headers=admin_headers,
        json={"assignAdminId": admin_id, "storyPoints": 8, "labels": ["vpn", "p1", "triaged"]},
    )
    assert upd_resp.status_code == 200
    assert upd_resp.json()["data"]["assigneeName"] == "super_admin User"
    assert upd_resp.json()["data"]["storyPoints"] == 8

    # Transition open -> in_progress -> resolved
    tr1 = await client.post(
        f"/api/tickets/{ticket_id}/transition",
        headers=admin_headers,
        json={"status": "in_progress"},
    )
    assert tr1.json()["data"]["status"] == "in_progress"

    tr2 = await client.post(
        f"/api/tickets/{ticket_id}/transition",
        headers=admin_headers,
        json={"status": "resolved", "resolutionSummary": "Restarted VPN gateway tunnel"},
    )
    assert tr2.json()["data"]["status"] == "resolved"
    assert tr2.json()["data"]["slaState"] == "met"

    # Add comment and work log
    c_resp = await client.post(
        f"/api/tickets/{ticket_id}/comments",
        headers=admin_headers,
        json={"comment": "Tunnel restored and verified with user."},
    )
    assert c_resp.json()["status"] is True

    w_resp = await client.post(
        f"/api/tickets/{ticket_id}/work-logs",
        headers=admin_headers,
        json={"timeSpentMinutes": 45, "description": "Diagnosed & re-established IPsec tunnel"},
    )
    assert w_resp.json()["data"]["totalTicketMinutes"] == 45

    # CSAT rating by reporter
    csat_resp = await client.post(
        f"/api/tickets/{ticket_id}/csat",
        headers=user_headers,
        json={"rating": 5, "feedback": "Super fast fix!"},
    )
    assert csat_resp.json()["data"]["userRating"] == 5

    # Verify full detail payload (comments, workLogs, statusHistory, checklist)
    det_resp = await client.get(f"/api/tickets/{ticket_id}", headers=admin_headers)
    detail = det_resp.json()["data"]
    assert len(detail["comments"]) >= 2  # AI triage comment + manual comment
    assert len(detail["workLogs"]) == 1
    assert len(detail["statusHistory"]) == 3  # None->open, open->in_progress, in_progress->resolved
    assert detail["userRating"] == 5

    # Delete issue as admin
    del_resp = await client.delete(f"/api/tickets/{ticket_id}", headers=admin_headers)
    assert del_resp.status_code == 200
    assert del_resp.json()["status"] is True

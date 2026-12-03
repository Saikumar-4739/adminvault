"""Tests for company-info endpoints."""

from __future__ import annotations

import hashlib

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.employee import Employee


async def _auth_headers(client: AsyncClient) -> dict[str, str]:
    pw = hashlib.sha256(b"Admin123!").hexdigest()
    await client.post(
        "/api/auth-users/registerUser",
        json={
            "fullName": "Admin",
            "companyId": 1,
            "email": "cadmin@example.com",
            "password": pw,
            "role": "super_admin",
        },
    )
    login = await client.post(
        "/api/auth-users/loginUser",
        json={"email": "cadmin@example.com", "password": pw},
    )
    return {"Authorization": f"Bearer {login.json()['accessToken']}"}


async def test_company_crud_and_validations(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    unauth = await client.post("/api/company-info/getAllCompanies", json={})
    assert unauth.status_code == 401

    headers = await _auth_headers(client)

    # Future year rejected
    future_resp = await client.post(
        "/api/company-info/createCompany",
        headers=headers,
        json={
            "companyName": "Future Corp",
            "location": "NYC",
            "estDate": "2030-01-01",
        },
    )
    assert future_resp.json()["status"] is False

    # Create valid company
    create_resp = await client.post(
        "/api/company-info/createCompany",
        headers=headers,
        json={
            "companyName": "Acme Corp",
            "location": "San Francisco",
            "estDate": "2020-05-01",
            "email": "info@acme.test",
            "phone": "1234567890",
        },
    )
    assert create_resp.json() == {
        "status": True,
        "code": 0,
        "message": "Company created successfully",
    }

    # List & dropdown
    all_resp = await client.post("/api/company-info/getAllCompanies", headers=headers, json={})
    assert all_resp.json()["status"] is True
    companies = all_resp.json()["data"]
    assert len(companies) == 1
    company_id = companies[0]["id"]

    dd_resp = await client.post(
        "/api/company-info/getAllCompaniesDropdown", headers=headers, json={}
    )
    assert dd_resp.json()["data"] == [{"id": company_id, "name": "Acme Corp"}]

    # Get single
    one_resp = await client.post(
        "/api/company-info/getCompany", headers=headers, json={"id": company_id}
    )
    assert one_resp.json()["data"][0]["companyName"] == "Acme Corp"

    # Update
    upd_resp = await client.post(
        "/api/company-info/updateCompany",
        headers=headers,
        json={"id": company_id, "location": "Austin"},
    )
    assert upd_resp.json()["status"] is True

    # Employee guard blocks delete
    db_session.add(
        Employee(
            company_id=company_id,
            first_name="Jane",
            last_name="Doe",
            email="jane@acme.test",
            department_id=1,
        )
    )
    await db_session.commit()

    blocked_del = await client.post(
        "/api/company-info/deleteCompany", headers=headers, json={"id": company_id}
    )
    assert blocked_del.json()["status"] is False
    assert "employee(s)" in blocked_del.json()["message"]

"""Tests for auth-users endpoints and JWT/bcrypt compatibility."""

from __future__ import annotations

import hashlib

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.employee import Employee


def _sha256_pw(raw: str) -> str:
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


async def test_register_login_me_refresh_and_logout(client: AsyncClient) -> None:
    pw_hash_client = _sha256_pw("Secret@123")

    # Register
    reg_resp = await client.post(
        "/api/auth-users/registerUser",
        json={
            "fullName": "Alice Admin",
            "companyId": 1,
            "email": "alice@example.com",
            "phNumber": "9998887776",
            "password": pw_hash_client,
            "role": "super_admin",
        },
    )
    assert reg_resp.status_code == 200
    assert reg_resp.json() == {
        "status": True,
        "code": 0,
        "message": "User Created Successfully",
    }

    # Duplicate email fails cleanly with GlobalResponse format
    dup_resp = await client.post(
        "/api/auth-users/registerUser",
        json={
            "fullName": "Alice Two",
            "companyId": 1,
            "email": "alice@example.com",
            "password": pw_hash_client,
        },
    )
    assert dup_resp.status_code == 200
    assert dup_resp.json()["status"] is False
    assert dup_resp.json()["message"] == "Email already exists"

    # Unauthenticated getMe returns 401
    unauth_me = await client.get("/api/auth-users/getMe")
    assert unauth_me.status_code == 401

    # Invalid password login
    bad_login = await client.post(
        "/api/auth-users/loginUser",
        json={"email": "alice@example.com", "password": _sha256_pw("WrongPass")},
    )
    assert bad_login.status_code == 200
    assert bad_login.json()["status"] is False
    assert bad_login.json()["code"] == 401

    # Valid login
    login_resp = await client.post(
        "/api/auth-users/loginUser",
        json={"email": "alice@example.com", "password": pw_hash_client},
    )
    assert login_resp.status_code == 200
    login_data = login_resp.json()
    assert login_data["status"] is True
    assert login_data["userInfo"]["email"] == "alice@example.com"
    assert login_data["userInfo"]["role"] == "super_admin"
    assert login_data["accessToken"]
    assert login_data["refreshToken"]
    assert len(login_data["menus"]) > 0

    headers = {"Authorization": f"Bearer {login_data['accessToken']}"}

    # getMe
    me_resp = await client.get("/api/auth-users/getMe", headers=headers)
    assert me_resp.status_code == 200
    assert me_resp.json()["status"] is True
    assert me_resp.json()["userInfo"]["fullName"] == "Alice Admin"

    # verify-password
    vp_ok = await client.post(
        "/api/auth-users/verify-password",
        headers=headers,
        json={"password": pw_hash_client},
    )
    assert vp_ok.json() == {"status": True, "code": 0, "message": "Password verified"}

    vp_bad = await client.post(
        "/api/auth-users/verify-password",
        headers=headers,
        json={"password": _sha256_pw("Wrong")},
    )
    assert vp_bad.json() == {"status": False, "code": 1, "message": "Invalid password"}

    # refresh-token rotates token
    old_refresh = login_data["refreshToken"]
    refresh_resp = await client.post(
        "/api/auth-users/refresh-token",
        json={"refreshToken": old_refresh},
    )
    assert refresh_resp.status_code == 200
    refresh_data = refresh_resp.json()
    assert refresh_data["status"] is True
    assert refresh_data["refreshToken"]

    # Reusing revoked refresh token fails
    reuse_resp = await client.post(
        "/api/auth-users/refresh-token",
        json={"refreshToken": old_refresh},
    )
    assert reuse_resp.json()["status"] is False
    assert reuse_resp.json()["code"] == 401

    # getAllUsers
    users_resp = await client.post(
        "/api/auth-users/getAllUsers",
        headers=headers,
        json={"id": 1},
    )
    assert users_resp.json()["status"] is True
    assert len(users_resp.json()["users"]) == 1

    # updateUser
    upd_resp = await client.post(
        "/api/auth-users/updateUser",
        headers=headers,
        json={"email": "alice@example.com", "fullName": "Alice Updated"},
    )
    assert upd_resp.json()["status"] is True

    # logOutUser revokes all tokens
    logout_resp = await client.post(
        "/api/auth-users/logOutUser",
        headers=headers,
        json={"email": "alice@example.com", "token": refresh_data["refreshToken"]},
    )
    assert logout_resp.json()["status"] is True

    after_logout_refresh = await client.post(
        "/api/auth-users/refresh-token",
        json={"refreshToken": refresh_data["refreshToken"]},
    )
    assert after_logout_refresh.json()["status"] is False

    # deleteUser
    del_resp = await client.post(
        "/api/auth-users/deleteUser",
        headers=headers,
        json={"email": "alice@example.com"},
    )
    assert del_resp.json()["status"] is True


async def test_access_requests_flow(client: AsyncClient, db_session: AsyncSession) -> None:
    # Seed admin user + employee record
    reg = await client.post(
        "/api/auth-users/registerUser",
        json={
            "fullName": "Admin",
            "companyId": 1,
            "email": "admin@example.com",
            "password": _sha256_pw("Admin123!"),
            "role": "super_admin",
        },
    )
    assert reg.json()["status"] is True
    login = await client.post(
        "/api/auth-users/loginUser",
        json={"email": "admin@example.com", "password": _sha256_pw("Admin123!")},
    )
    headers = {"Authorization": f"Bearer {login.json()['accessToken']}"}

    # Employee not in directory -> rejected
    no_emp = await client.post(
        "/api/auth-users/requestAccess",
        json={"name": "Bob", "email": "bob@example.com", "description": "Need access"},
    )
    assert no_emp.json()["status"] is False

    # Add employee to directory
    db_session.add(
        Employee(
            company_id=1,
            first_name="Bob",
            last_name="Builder",
            email="bob@example.com",
            department_id=1,
        )
    )
    await db_session.commit()

    # Now requestAccess succeeds
    ok_req = await client.post(
        "/api/auth-users/requestAccess",
        json={"name": "Bob Builder", "email": "bob@example.com", "description": "Need access"},
    )
    assert ok_req.json()["status"] is True

    list_resp = await client.get("/api/auth-users/getAccessRequests", headers=headers)
    assert list_resp.json()["status"] is True
    requests_list = list_resp.json()["requests"]
    assert len(requests_list) == 1
    req_id = requests_list[0]["id"]

    close_resp = await client.post(
        "/api/auth-users/closeAccessRequest",
        headers=headers,
        json={"id": req_id},
    )
    assert close_resp.json()["status"] is True

    del_resp = await client.post(
        "/api/auth-users/deleteAccessRequest",
        headers=headers,
        json={"id": req_id},
    )
    assert del_resp.json()["status"] is True

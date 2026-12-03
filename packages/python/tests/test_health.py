"""Tests for root, health, and OpenAPI docs endpoints."""

from __future__ import annotations

from httpx import AsyncClient


async def test_root_api(client: AsyncClient) -> None:
    resp = await client.get("/api")
    assert resp.status_code == 200
    assert resp.json() == {"message": "Hello API"}


async def test_health_check(client: AsyncClient) -> None:
    resp = await client.get("/api/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": True, "code": 0, "message": "OK"}


async def test_swagger_docs_and_openapi(client: AsyncClient) -> None:
    docs_resp = await client.get("/docs")
    assert docs_resp.status_code == 200

    openapi_resp = await client.get("/openapi.json")
    assert openapi_resp.status_code == 200
    assert openapi_resp.json()["info"]["title"] == "Admin Vault"

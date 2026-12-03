"""FastAPI application entrypoint with /api prefix, Swagger /docs, and Socket.IO."""

from __future__ import annotations

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

import socketio
from fastapi import APIRouter, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.database import dispose_db, init_db
from app.routers import (
    assets_info,
    audit_logs,
    auth_users,
    company_info,
    custom_fields,
    email,
    health,
    iam,
    integrations,
    intelligence,
    notifications,
    role_menus,
    tenants,
    tickets,
    workflows,
)
from app.sockets.gateway import sio


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncGenerator[None, None]:
    await init_db()
    yield
    await dispose_db()


def create_app() -> FastAPI:
    application = FastAPI(
        title="Admin Vault",
        version="1.0",
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        lifespan=lifespan,
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origin_regex="https?://.*",
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    api_router = APIRouter(prefix="/api")
    api_router.add_api_route("", health.get_data, methods=["GET"], include_in_schema=False)
    api_router.include_router(health.router)
    api_router.include_router(auth_users.router)
    api_router.include_router(company_info.router)
    api_router.include_router(email.router)
    api_router.include_router(notifications.router)
    api_router.include_router(custom_fields.router)
    api_router.include_router(role_menus.router)
    api_router.include_router(audit_logs.router)
    api_router.include_router(assets_info.router)
    api_router.include_router(iam.router)
    api_router.include_router(tenants.router)
    api_router.include_router(integrations.router)
    api_router.include_router(workflows.router)
    api_router.include_router(intelligence.router)
    api_router.include_router(tickets.router)

    application.include_router(api_router)
    return application


app = create_app()
asgi_app = socketio.ASGIApp(sio, other_asgi_app=app, socketio_path="/socket.io")

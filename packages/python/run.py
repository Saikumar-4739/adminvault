"""Entrypoint to launch the Admin Vault Python FastAPI + Socket.IO backend."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import uvicorn

# Ensure packages/python is on sys.path regardless of CWD
BACKEND_DIR = Path(__file__).resolve().parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import get_settings  # noqa: E402


def main() -> None:
    settings = get_settings()
    reload_enabled = os.environ.get("UVICORN_RELOAD", "").lower() in {"1", "true", "yes"} or (
        settings.node_env != "production" and "--reload" in sys.argv
    )
    uvicorn.run(
        "app.main:asgi_app",
        host="0.0.0.0",
        port=settings.port,
        reload=reload_enabled,
        reload_dirs=[str(BACKEND_DIR / "app")] if reload_enabled else None,
        log_level="info",
    )


if __name__ == "__main__":
    main()

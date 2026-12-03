"""Standardized response classes and application errors."""

from __future__ import annotations

from typing import Any


class AppError(Exception):
    """Domain/application error matching NestJS ErrorResponse semantics."""

    def __init__(self, code: int, message: str, status_code: int = 400, data: Any = None) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code
        self.data = data


def global_response(
    status: bool,
    code: int,
    message: str,
    data: Any = None,
) -> dict[str, Any]:
    """Build a GlobalResponse-compatible JSON dict."""
    payload: dict[str, Any] = {
        "status": status,
        "code": code,
        "message": message,
    }
    if data is not None:
        payload["data"] = data
    return payload


def error_to_response(exc: Exception) -> dict[str, Any]:
    """Convert an exception into the NestJS returnException(Class, err) payload."""
    if isinstance(exc, AppError):
        return {"status": False, "code": exc.code, "message": exc.message}
    return {"status": False, "code": 0, "message": str(exc) or "An error occurred"}

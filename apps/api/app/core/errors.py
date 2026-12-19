"""Stable error codes and envelope construction.

Every failure response uses the same shape as the success path
(Docs/SPECIFICATION_RECONCILIATION.md section 5):

    {"success": false, "message": str, "error": {"code": str, "details": any}}

Error codes are strings in the response and an enum in code so a typo cannot ship.
"""

from __future__ import annotations

from enum import StrEnum
from typing import Any

from fastapi.responses import JSONResponse

from app.schemas.common import ApiError, ApiFailure


class ErrorCode(StrEnum):
    BAD_REQUEST = "BAD_REQUEST"
    UNAUTHORIZED = "UNAUTHORIZED"
    FORBIDDEN = "FORBIDDEN"
    NOT_FOUND = "NOT_FOUND"
    METHOD_NOT_ALLOWED = "METHOD_NOT_ALLOWED"
    CONFLICT = "CONFLICT"
    VALIDATION_ERROR = "VALIDATION_ERROR"
    GONE = "GONE"
    RATE_LIMIT_EXCEEDED = "RATE_LIMIT_EXCEEDED"
    INTERNAL_ERROR = "INTERNAL_ERROR"


# HTTP status to stable error code. Anything unlisted becomes INTERNAL_ERROR.
_STATUS_CODES: dict[int, ErrorCode] = {
    400: ErrorCode.BAD_REQUEST,
    401: ErrorCode.UNAUTHORIZED,
    403: ErrorCode.FORBIDDEN,
    404: ErrorCode.NOT_FOUND,
    405: ErrorCode.METHOD_NOT_ALLOWED,
    409: ErrorCode.CONFLICT,
    410: ErrorCode.GONE,
    422: ErrorCode.VALIDATION_ERROR,
    429: ErrorCode.RATE_LIMIT_EXCEEDED,
}


def code_for_status(status_code: int) -> ErrorCode:
    """Map an HTTP status to a stable error code."""
    return _STATUS_CODES.get(status_code, ErrorCode.INTERNAL_ERROR)


def error_response(
    *,
    status_code: int,
    message: str,
    code: ErrorCode | None = None,
    details: Any | None = None,
) -> JSONResponse:
    """Build the failure envelope as a JSON response."""
    failure = ApiFailure(
        message=message,
        error=ApiError(code=str(code or code_for_status(status_code)), details=details),
    )
    return JSONResponse(status_code=status_code, content=failure.model_dump())

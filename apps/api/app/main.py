"""FastAPI application entry point.

Run locally with:
    uv run uvicorn app.main:app --reload --port 8000
"""

import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.api.v1.router import api_router
from app.core.config import get_settings
from app.core.errors import ErrorCode, code_for_status, error_response
from app.domain.errors import DomainError
from app.infra.postgrest import PostgrestError

logger = logging.getLogger("wami.api")


def _validation_details(exc: RequestValidationError) -> list[dict[str, object]]:
    """Keep only the parts of a validation error that are safe to return."""
    details: list[dict[str, object]] = []
    for error in exc.errors():
        details.append(
            {
                "location": [str(part) for part in error.get("loc", ())],
                "message": str(error.get("msg", "invalid value")),
                "type": str(error.get("type", "value_error")),
            }
        )
    return details


def create_app() -> FastAPI:
    """Build the FastAPI application."""
    settings = get_settings()

    application = FastAPI(
        title=f"{settings.app_name} API",
        description="Location clarification and verification API for Wami AI.",
        version=settings.app_version,
        openapi_url=f"{settings.api_v1_prefix}/openapi.json",
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=[settings.frontend_origin],
        allow_credentials=False,
        allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "Idempotency-Key", "X-Dev-Profile-Id"],
    )

    application.include_router(api_router, prefix=settings.api_v1_prefix)

    @application.exception_handler(StarletteHTTPException)
    async def http_exception_handler(
        request: Request, exc: StarletteHTTPException
    ) -> JSONResponse:
        """Return the standard envelope for 404, 405 and any other HTTP error."""
        message = exc.detail if isinstance(exc.detail, str) else "Request failed"
        return error_response(
            status_code=exc.status_code,
            message=message,
            code=code_for_status(exc.status_code),
        )

    @application.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        """Return the standard envelope for request validation failures."""
        return error_response(
            status_code=422,
            message="Request validation failed",
            code=ErrorCode.VALIDATION_ERROR,
            details=_validation_details(exc),
        )

    @application.exception_handler(DomainError)
    async def domain_error_handler(request: Request, exc: DomainError) -> JSONResponse:
        """A business rule rejected the request. 409 with the rule's own message."""
        return error_response(
            status_code=409,
            message=str(exc),
            code=ErrorCode.CONFLICT,
        )

    @application.exception_handler(PostgrestError)
    async def postgrest_error_handler(request: Request, exc: PostgrestError) -> JSONResponse:
        """Map database constraint failures to honest HTTP statuses.

        A check or unique violation means the caller asked for something the schema
        refuses, so it is a 409 and not a 500. The Postgres message is returned because
        these messages describe the constraint, not the data.
        """
        if exc.code in {"23505", "23514", "23503"}:
            return error_response(
                status_code=409,
                message=exc.message,
                code=ErrorCode.CONFLICT,
                details={"constraint": exc.code},
            )
        if exc.code == "42501":
            return error_response(
                status_code=403,
                message="The database refused the operation",
                code=ErrorCode.FORBIDDEN,
            )
        logger.error("database error: %s", exc)
        return error_response(
            status_code=503,
            message="The database is unavailable",
            code=ErrorCode.INTERNAL_ERROR,
        )

    @application.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
        """Return the standard envelope for unexpected failures without leaking detail."""
        logger.exception("unhandled error on %s %s", request.method, request.url.path)
        return error_response(
            status_code=500,
            message="An unexpected error occurred",
            code=ErrorCode.INTERNAL_ERROR,
        )

    @application.get("/", include_in_schema=False)
    async def root() -> dict[str, str]:
        return {
            "service": "wami-api",
            "health": f"{settings.api_v1_prefix}/health",
            "docs": "/docs",
        }

    return application


app = create_app()

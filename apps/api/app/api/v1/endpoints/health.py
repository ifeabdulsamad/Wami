"""Health endpoint.

Public, unauthenticated, and secret free. It reports process liveness and whether
the database is actually reachable: credentials present is not the same as ready,
so readiness is established by one authenticated request to Supabase with a short
timeout. It never returns credential values and never fails because a dependency
is missing or slow.
"""

from datetime import UTC, datetime

from fastapi import APIRouter

from app.core.config import Settings, get_settings
from app.infra.supabase import database_ready
from app.schemas.health import HealthData, HealthDependencies, HealthResponse

router = APIRouter(tags=["health"])


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Service and dependency readiness",
)
async def health() -> HealthResponse:
    """Return service status and dependency readiness."""
    settings: Settings = get_settings()

    if not settings.database_configured:
        database_state = "not_configured"
    else:
        try:
            reachable = await database_ready(
                settings.supabase_url, settings.supabase_service_role_key
            )
        except Exception:  # noqa: BLE001 - a broken probe must not take down /health
            reachable = False
        database_state = "ready" if reachable else "unavailable"

    return HealthResponse(
        message=f"{settings.app_name} API is healthy",
        data=HealthData(
            status="ok",
            service="wami-api",
            version=settings.app_version,
            environment=settings.app_env,
            timestamp=datetime.now(UTC),
            dependencies=HealthDependencies(database=database_state),
        ),
        meta=None,
    )

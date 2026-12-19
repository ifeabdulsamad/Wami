"""Health endpoint.

Public, unauthenticated, and secret free. It reports process liveness and whether
server-side database credentials are present. It never returns credential values
and never fails because a dependency is missing.
"""

from datetime import UTC, datetime

from fastapi import APIRouter

from app.core.config import Settings, get_settings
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
    database_state = "not_configured" if not settings.database_configured else "ready"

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

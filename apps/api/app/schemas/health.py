"""Health endpoint schemas. Mirrored in packages/api-contracts."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel

from app.schemas.common import ApiSuccess


class HealthDependencies(BaseModel):
    """Readiness of downstream dependencies. Never includes credentials."""

    database: Literal["ready", "not_configured", "unavailable"]


class HealthData(BaseModel):
    """Health payload."""

    status: Literal["ok", "degraded"]
    service: str
    version: str
    environment: str
    timestamp: datetime
    dependencies: HealthDependencies


class HealthResponse(ApiSuccess[HealthData]):
    """Envelope returned by GET /api/v1/health."""

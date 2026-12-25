"""Standard API response envelope.

Contract: Docs/SPECIFICATION_RECONCILIATION.md section 5, sourced from WAMI-API-005
section 3.4. Every endpoint returns either an ApiSuccess or ApiFailure shape.
"""

from typing import Any, Literal

from pydantic import BaseModel, Field


class ApiError(BaseModel):
    """Machine readable error detail."""

    code: str = Field(description="Stable machine readable error code.")
    details: Any | None = Field(default=None, description="Optional structured detail.")


class ApiFailure(BaseModel):
    """Failure envelope."""

    success: Literal[False] = False
    message: str
    error: ApiError


class ApiSuccess[DataT](BaseModel):
    """Success envelope."""

    success: Literal[True] = True
    message: str
    data: DataT
    meta: dict[str, Any] | None = None

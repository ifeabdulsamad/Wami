"""Request and response schemas for the address extraction utility."""

from __future__ import annotations

from pydantic import BaseModel, Field

from app.domain.location_extraction import StructuredAddress


class ExtractionRequest(BaseModel):
    message: str = Field(min_length=1, max_length=1000)


class ExtractionResult(BaseModel):
    """What the model extracted, plus which provider answered.

    There are no coordinates here on purpose. ``searchable`` tells the caller whether the
    extraction contains something a geocoder could be asked about.
    """

    language: str
    original_text: str
    structured_address: StructuredAddress
    missing_information: list[str]
    requires_clarification: bool
    confidence: float
    searchable: bool
    provider: str
    model: str
    latency_ms: int
    repair_attempts: int
    prompt_id: str
    prompt_version: str

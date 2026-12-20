"""Direct address extraction endpoint.

Listed in ``Docs/SPECIFICATION_RECONCILIATION.md`` section 5 as
``POST /api/v1/addresses/extract`` for vendor and admin callers: a utility that runs the
same extraction the conversation orchestrator uses, without a conversation attached.

It is read-only. Nothing is written to the database, no session is touched, and the
response contains no coordinates. The real confirmation path stays
``POST /api/v1/public/verify/{token}/confirm``.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException

from app.api.deps import VendorContext, get_current_vendor
from app.core.config import Settings, get_settings
from app.domain.location_extraction import AddressExtraction
from app.domain.prompts import (
    EXTRACTION_SYSTEM_PROMPT,
    PROMPT_ID,
    PROMPT_VERSION,
    build_extraction_prompt,
)
from app.integrations.llm.base import (
    LLMAuthenticationError,
    LLMError,
    LLMMessage,
    LLMRateLimitError,
    LLMSchemaValidationError,
    LLMTimeoutError,
)
from app.integrations.llm.registry import build_llm_provider
from app.schemas.common import ApiSuccess
from app.schemas.extraction import ExtractionRequest, ExtractionResult

router = APIRouter(prefix="/addresses", tags=["addresses"])


def _failure(error: LLMError) -> HTTPException:
    """Map a normalised provider error to an HTTP error the vendor screen can show."""
    if isinstance(error, LLMRateLimitError):
        return HTTPException(
            status_code=429, detail="The language model is busy. Try again in a moment."
        )
    if isinstance(error, LLMAuthenticationError):
        return HTTPException(
            status_code=503,
            detail="The language model is not configured correctly on the server.",
        )
    if isinstance(error, LLMTimeoutError):
        return HTTPException(
            status_code=503, detail="The language model did not answer in time."
        )
    if isinstance(error, LLMSchemaValidationError):
        return HTTPException(
            status_code=503,
            detail="The language model returned an answer that could not be used.",
        )
    return HTTPException(status_code=503, detail="The language model is unavailable.")


@router.post("/extract", response_model=ApiSuccess[ExtractionResult])
async def extract_address(
    payload: ExtractionRequest,
    vendor: Annotated[VendorContext, Depends(get_current_vendor)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> ApiSuccess[ExtractionResult]:
    """Extract structured location clues from one description."""
    _ = vendor  # the dependency is the authorisation check
    try:
        provider = build_llm_provider(settings)
    except LLMError as error:
        raise HTTPException(status_code=503, detail=str(error)) from None

    messages = [
        LLMMessage(role="system", content=EXTRACTION_SYSTEM_PROMPT),
        LLMMessage(role="user", content=build_extraction_prompt(message=payload.message)),
    ]

    try:
        result = await provider.generate_structured(messages, AddressExtraction)
    except LLMError as error:
        raise _failure(error) from None

    extraction = result.data.locked_to_message(payload.message)
    return ApiSuccess(
        message="Address extracted",
        data=ExtractionResult(
            language=str(extraction.language),
            original_text=extraction.original_text,
            structured_address=extraction.structured_address,
            missing_information=extraction.missing_information,
            requires_clarification=extraction.requires_clarification,
            confidence=extraction.confidence,
            searchable=extraction.structured_address.is_searchable(),
            provider=result.provider,
            model=result.model,
            latency_ms=result.latency_ms,
            repair_attempts=result.repair_attempts,
            prompt_id=PROMPT_ID,
            prompt_version=PROMPT_VERSION,
        ),
    )

"""Parsing and validating raw model text into a Pydantic model.

Model output is untrusted input. Nothing here trusts the provider's JSON mode, strips a
markdown fence without checking it, or raises the provider's own error type at the caller.
"""

from __future__ import annotations

import json
import re
from typing import TYPE_CHECKING

from pydantic import BaseModel
from pydantic import ValidationError as PydanticValidationError

if TYPE_CHECKING:
    from app.integrations.llm.base import LLMMessage

_FENCE_PATTERN = re.compile(r"^```(?:json|JSON)?\s*(.*?)\s*```$", re.DOTALL)
MAX_PROBLEM_CHARS = 400
MAX_PROBLEMS = 5


class SchemaProblem(ValueError):
    """A short, model-readable description of why a response was unusable."""


def summarise_validation_error(error: PydanticValidationError) -> str:
    """One line per problem, without echoing the model's values back into a prompt."""
    problems: list[str] = []
    for detail in error.errors()[:MAX_PROBLEMS]:
        location = ".".join(str(part) for part in detail.get("loc", ())) or "root"
        message = str(detail.get("msg", "invalid value"))
        problems.append(f"{location}: {message}")
    summary = "; ".join(problems)
    return summary[:MAX_PROBLEM_CHARS]


def _strip_fence(text: str) -> str:
    match = _FENCE_PATTERN.match(text)
    return match.group(1) if match else text


def parse_structured[ModelT: BaseModel](raw_text: str, model: type[ModelT]) -> ModelT:
    """Parse one JSON object from ``raw_text`` and validate it as ``model``.

    Raises ``SchemaProblem`` with a message written for the repair prompt, not for a log
    reader. The message never contains the offending values.
    """
    text = _strip_fence((raw_text or "").strip())
    if not text:
        raise SchemaProblem("the response was empty")

    try:
        payload = json.loads(text)
    except json.JSONDecodeError:
        raise SchemaProblem("the response was not valid JSON") from None

    if not isinstance(payload, dict):
        raise SchemaProblem("the response was JSON but not an object")

    try:
        return model.model_validate(payload)
    except PydanticValidationError as error:
        raise SchemaProblem(summarise_validation_error(error)) from None


def build_repair_messages(
    messages: list[LLMMessage],
    raw_text: str,
    problem: str,
) -> list[LLMMessage]:
    """Append the bad answer and a correction request to the conversation.

    One repair attempt, no more: the caller turns a second failure into a normalised
    provider error instead of looping on a model that cannot produce the schema.
    """
    from app.integrations.llm.base import LLMMessage

    repair = LLMMessage(
        role="user",
        content=(
            f"Your previous reply could not be used: {problem}. "
            "Send the corrected JSON object only, with no explanation and no markdown."
        ),
    )
    return [*messages, LLMMessage(role="assistant", content=raw_text[:4000]), repair]

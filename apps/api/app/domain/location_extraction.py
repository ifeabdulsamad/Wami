"""Structured location clues extracted from a customer's own words.

This is the schema the language model must fill in. It mirrors the address extraction
schema in ``AI AGENT ARCHITECTURE AND TOOL SPECIFICATIONS.md`` section 5.2 and the
orchestrator response in section 7.1.

Two rules are enforced by the schema itself, not by the prompt:

1. There is no coordinate field anywhere. A response that smuggles ``latitude``,
   ``longitude``, ``lat``, ``lng``, ``coordinates`` or ``gps`` under any nesting is
   rejected before it can reach application code. Coordinates only ever come from a
   mapping provider or the customer's own GPS, and only after the customer confirms one.
2. ``original_text`` is required but is overwritten with the customer's actual message
   after validation (``locked_to_message``). The model's copy is never stored, so the
   immutable ``addresses.original_description`` cannot be rewritten by a model.

Everything else here is deliberately permissive: a description such as "behind the
filling station for Tanke" has no street, and "no street" is a real answer, not a
validation failure.
"""

from __future__ import annotations

from enum import StrEnum
from typing import Any, Self

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.domain.next_actions import NextAction


class Language(StrEnum):
    """Supported languages, matching the ``supported_language`` database enum."""

    ENGLISH = "en"
    YORUBA = "yo"
    PIDGIN = "pcm"
    HAUSA = "ha"


# Keys that would carry coordinates. Checked case-insensitively at any depth.
FORBIDDEN_COORDINATE_KEYS: frozenset[str] = frozenset(
    {
        "latitude",
        "longitude",
        "lat",
        "lng",
        "lon",
        "coords",
        "coordinates",
        "geopoint",
        "geolocation",
        "gps",
    }
)

MAX_LANDMARKS = 8
MAX_DIRECTIONS = 5
MAX_MISSING_ITEMS = 5


def find_coordinate_key(value: Any, path: str = "") -> str | None:
    """Return the dotted path of the first coordinate-like key, or None.

    Runs over the raw JSON before Pydantic drops unknown fields, so a model that answers
    with coordinates is caught rather than silently ignored.
    """
    if isinstance(value, dict):
        for key, child in value.items():
            here = f"{path}.{key}" if path else str(key)
            if str(key).lower() in FORBIDDEN_COORDINATE_KEYS:
                return here
            found = find_coordinate_key(child, here)
            if found:
                return found
    elif isinstance(value, list):
        for index, child in enumerate(value):
            found = find_coordinate_key(child, f"{path}[{index}]")
            if found:
                return found
    return None


def _clean_text(value: Any, *, limit: int = 200) -> str | None:
    """Trim and collapse whitespace; an empty string becomes None."""
    if value is None:
        return None
    if not isinstance(value, str):
        value = str(value)
    cleaned = " ".join(value.split())
    if not cleaned:
        return None
    return cleaned[:limit]


def _clean_list(value: Any, *, limit: int, item_limit: int = 160) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        value = [value]
    if not isinstance(value, list):
        return []
    items: list[str] = []
    for entry in value:
        cleaned = _clean_text(entry, limit=item_limit)
        if cleaned and cleaned not in items:
            items.append(cleaned)
    return items[:limit]


class _NoCoordinates(BaseModel):
    """Shared guard: refuse any coordinate-like key in the raw model output."""

    model_config = ConfigDict(extra="ignore")

    @model_validator(mode="before")
    @classmethod
    def _reject_coordinate_keys(cls, data: Any) -> Any:
        if isinstance(data, dict):
            found = find_coordinate_key(data)
            if found:
                raise ValueError(
                    f"field '{found}' is not allowed: coordinates are never produced by the model"
                )
        return data


class Landmark(_NoCoordinates):
    """A landmark the customer mentioned, with how it relates to the destination."""

    name: str = Field(min_length=1, max_length=120)
    type: str | None = Field(default=None, max_length=60)
    relationship: str | None = Field(default=None, max_length=80)

    @field_validator("name", mode="before")
    @classmethod
    def _clean_name(cls, value: Any) -> Any:
        return _clean_text(value, limit=120)

    @field_validator("type", "relationship", mode="before")
    @classmethod
    def _clean_optional(cls, value: Any) -> Any:
        return _clean_text(value, limit=80)


class StructuredAddress(_NoCoordinates):
    """What the customer said, broken into the pieces a geocoder can search for."""

    state: str | None = Field(default=None, max_length=80)
    city: str | None = Field(default=None, max_length=80)
    neighbourhood: str | None = Field(default=None, max_length=120)
    street: str | None = Field(default=None, max_length=160)
    landmarks: list[Landmark] = Field(default_factory=list, max_length=MAX_LANDMARKS)
    directions: list[str] = Field(default_factory=list, max_length=MAX_DIRECTIONS)

    @field_validator("state", "city", "neighbourhood", "street", mode="before")
    @classmethod
    def _clean_fields(cls, value: Any) -> Any:
        return _clean_text(value, limit=160)

    @field_validator("directions", mode="before")
    @classmethod
    def _clean_directions(cls, value: Any) -> list[str]:
        return _clean_list(value, limit=MAX_DIRECTIONS)

    @field_validator("landmarks", mode="before")
    @classmethod
    def _clean_landmarks(cls, value: Any) -> Any:
        if value is None:
            return []
        # A model sometimes writes a landmark as a bare string. Accept it, with no
        # invented type or relationship.
        if isinstance(value, list):
            return [{"name": item} if isinstance(item, str) else item for item in value]
        return value

    def is_searchable(self) -> bool:
        """True when there is at least one concrete place to ask a geocoder about.

        A city alone is weak evidence, but it is still a legitimate search area, so it
        counts. What does not count is a description made only of relationships
        ("behind the fence").
        """
        return bool(self.neighbourhood or self.street or self.city or self.landmarks)

    def has_place_anchor(self) -> bool:
        """True when the description locates itself: a city, an area or a street.

        A landmark on its own ("the yellow gate", "the old market") does not anchor a
        search. Nigeria has an old market in almost every town, and a geocoder asked for
        "yellow gate" will either return nothing or return the wrong state. A landmark
        becomes searchable once it sits inside a known area.
        """
        return bool(self.city or self.neighbourhood or self.street)


class AddressExtraction(_NoCoordinates):
    """One extraction pass over one customer message."""

    language: Language
    original_text: str = Field(min_length=1, max_length=2000)
    structured_address: StructuredAddress
    missing_information: list[str] = Field(default_factory=list, max_length=MAX_MISSING_ITEMS)
    requires_clarification: bool
    confidence: float = Field(ge=0.0, le=1.0)

    @field_validator("missing_information", mode="before")
    @classmethod
    def _clean_missing(cls, value: Any) -> list[str]:
        return _clean_list(value, limit=MAX_MISSING_ITEMS)

    @model_validator(mode="after")
    def _align_clarification_flags(self) -> AddressExtraction:
        """Make ``requires_clarification`` and ``missing_information`` agree.

        A model that says clarification is needed without naming what is missing gets a
        generic reason instead of a failed turn; a model that lists gaps but says no
        clarification is needed is overruled, because asking is the safe direction.
        """
        if self.requires_clarification and not self.missing_information:
            self.missing_information = ["more detail about the exact destination"]
        if self.missing_information and not self.requires_clarification:
            self.requires_clarification = True
        return self

    def locked_to_message(self, message: str) -> Self:
        """Return a copy whose ``original_text`` is the customer's actual message.

        The model's transcription is never trusted as the record of what was said.
        """
        return self.model_copy(update={"original_text": message})


class TurnProposal(AddressExtraction):
    """What the model proposes the orchestrator should do next.

    The proposal is advisory. ``app.domain.orchestrator.plan_turn`` decides whether the
    proposed action is allowed and may replace it.
    """

    intent: str = Field(min_length=1, max_length=60)
    next_action: NextAction
    customer_response: str = Field(min_length=1, max_length=1000)
    conversation_complete: bool = False

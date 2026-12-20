"""Schemas for the customer conversation route (T-011).

One turn in, one turn out. Nothing here carries a coordinate: the clues object is the
textual extraction only, and coordinates stay on the candidate/confirm path.
"""

from __future__ import annotations

from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field


class MessageRequest(BaseModel):
    """One customer message. ``content`` is the customer's own words, unedited."""

    content: str = Field(min_length=1, max_length=1000)
    input_type: Literal["text", "speech_transcription", "dtmf"] = "text"


class Clues(BaseModel):
    """Textual location clues extracted from the conversation so far."""

    state: str | None = None
    city: str | None = None
    neighbourhood: str | None = None
    street: str | None = None
    landmarks: list[str] = Field(default_factory=list)
    directions: list[str] = Field(default_factory=list)
    searchable: bool = False
    has_place_anchor: bool = False


class MessageTurn(BaseModel):
    """What the customer screen needs after one message."""

    conversation_id: UUID
    customer_message_id: UUID
    assistant_message_id: UUID
    reply: str
    next_action: str
    conversation_state: str
    conversation_status: str
    language: str
    clarifications_asked: int
    clarification_limit: int
    conversation_complete: bool
    clues: Clues | None = None
    provider: str | None = None
    model: str | None = None
    fallback_used: bool = False
    duplicate: bool = False


class ConversationMessage(BaseModel):
    id: UUID
    sender: str
    content: str
    language: str | None = None
    input_type: str
    created_at: str


class ConversationView(BaseModel):
    conversation_id: UUID
    current_state: str
    status: str
    language: str
    conversation_complete: bool
    messages: list[ConversationMessage]

"""POST and GET /api/v1/public/verify/{token}/messages over HTTP, with no network.

The provider is the scripted fake from the domain tests and the repository is an in-memory
double, so every assertion here is about the route's own behaviour: what it stores, in
which order, what it returns, and what it refuses.
"""

from __future__ import annotations

import json
from typing import Any
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.api.deps import SessionContext, get_repository, get_verification_session
from app.core.config import Settings, get_settings
from app.integrations.llm.base import LLMProviderUnavailableError
from app.integrations.llm.providers.fake import FakeLLMProvider
from app.main import create_app

TOKEN = "tok_public_conversation_test"
SESSION_ID = str(uuid4())
DELIVERY_ID = str(uuid4())
ADDRESS_ID = str(uuid4())
CUSTOMER_ID = str(uuid4())

CLARIFY_PROPOSAL: dict[str, Any] = {
    "language": "pcm",
    "original_text": "house behind filling station",
    "structured_address": {
        "state": None,
        "city": "Ilorin",
        "neighbourhood": "Tanke",
        "street": None,
        "landmarks": [
            {"name": "filling station", "type": "fuel_station", "relationship": "behind"}
        ],
        "directions": ["behind the filling station"],
    },
    "missing_information": ["which filling station"],
    "requires_clarification": True,
    "confidence": 0.8,
    "intent": "provide_location",
    "next_action": "ask_clarification",
    "customer_response": "Which filling station do you mean?",
}

SEARCH_PROPOSAL: dict[str, Any] = {
    "language": "en",
    "original_text": "Green Valley Restaurant, Tanke, Ilorin",
    "structured_address": {
        "state": "Kwara",
        "city": "Ilorin",
        "neighbourhood": "Tanke",
        "street": None,
        "landmarks": [
            {"name": "Green Valley Restaurant", "type": "restaurant", "relationship": "at"}
        ],
        "directions": [],
    },
    "missing_information": [],
    "requires_clarification": False,
    "confidence": 0.93,
    "intent": "provide_location",
    "next_action": "search_location",
    "customer_response": "Thank you. That is enough for me to look for the location now.",
}


class FakeRepository:
    """In-memory stand-in for the repository methods the conversation routes use."""

    def __init__(self) -> None:
        self.conversations: dict[str, dict[str, Any]] = {}
        self.messages: list[dict[str, Any]] = []
        self.ai_events: list[dict[str, Any]] = []
        self.audit: list[Any] = []
        self.session_patches: list[dict[str, Any]] = []

    async def get_active_conversation(self, verification_session_id: str) -> dict[str, Any] | None:
        for row in self.conversations.values():
            if (
                row["verification_session_id"] == verification_session_id
                and row["status"] == "active"
            ):
                return row
        return None

    async def create_conversation(self, **kwargs: Any) -> dict[str, Any]:
        row = {
            "id": str(uuid4()),
            "current_state": "INITIALIZED",
            "status": "active",
            "created_at": "2026-12-20T10:00:00+00:00",
            **kwargs,
        }
        self.conversations[row["id"]] = row
        return row

    async def update_conversation(
        self, conversation_id: str, patch: dict[str, Any]
    ) -> list[dict[str, Any]]:
        self.conversations[conversation_id].update(patch)
        return [self.conversations[conversation_id]]

    async def create_message(self, row: dict[str, Any]) -> dict[str, Any]:
        stored = {
            "id": str(uuid4()),
            "created_at": f"2026-12-20T10:00:{len(self.messages):02d}+00:00",
            **row,
        }
        self.messages.append(stored)
        return stored

    async def list_messages(self, conversation_id: str) -> list[dict[str, Any]]:
        return [m for m in self.messages if m["conversation_id"] == conversation_id]

    async def append_ai_event(self, row: dict[str, Any]) -> dict[str, Any]:
        stored = {
            "id": str(uuid4()),
            "created_at": f"2026-12-20T10:00:{len(self.ai_events):02d}+00:00",
            **row,
        }
        self.ai_events.append(stored)
        return stored

    async def list_ai_events(self, conversation_id: str) -> list[dict[str, Any]]:
        return [e for e in self.ai_events if e["conversation_id"] == conversation_id]

    async def append_audit(self, event: Any) -> None:
        self.audit.append(event)

    async def update_session(self, session_id: str, patch: dict[str, Any]) -> list[dict[str, Any]]:
        self.session_patches.append(patch)
        return []


def _ctx(
    *,
    session_status: str = "pending",
    verification_status: str = "pending",
    preferred_language: str = "en",
) -> SessionContext:
    return SessionContext(
        session={
            "id": SESSION_ID,
            "address_id": ADDRESS_ID,
            "delivery_id": DELIVERY_ID,
            "session_status": session_status,
            "expires_at": "2099-01-01T00:00:00+00:00",
        },
        delivery={
            "id": DELIVERY_ID,
            "reference": "WAMI-TEST01",
            "customer_id": CUSTOMER_ID,
            "status": "awaiting_address",
            "customers": {
                "id": CUSTOMER_ID,
                "full_name": "Aisha Bello",
                "preferred_language": preferred_language,
            },
        },
        address={
            "id": ADDRESS_ID,
            "original_description": "my house dey behind the filling station for Tanke",
            "verification_status": verification_status,
        },
    )


def _client(
    monkeypatch: pytest.MonkeyPatch,
    *,
    provider: object,
    repo: FakeRepository | None = None,
    ctx: SessionContext | None = None,
) -> tuple[TestClient, FakeRepository]:
    import app.api.v1.endpoints.public_verify as public_verify

    repository = repo or FakeRepository()
    if isinstance(provider, BaseException):
        def _raise(settings: Any) -> Any:
            raise provider
        monkeypatch.setattr(public_verify, "build_llm_provider", _raise)
    else:
        monkeypatch.setattr(public_verify, "build_llm_provider", lambda settings: provider)

    application = create_app()
    application.dependency_overrides[get_verification_session] = lambda: ctx or _ctx()
    application.dependency_overrides[get_repository] = lambda: repository
    application.dependency_overrides[get_settings] = lambda: Settings(llm_provider="deepseek")
    return TestClient(application), repository


def test_first_message_creates_the_conversation_and_stores_both_rows(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    provider = FakeLLMProvider([json.dumps(CLARIFY_PROPOSAL)])
    client, repo = _client(monkeypatch, provider=provider)

    response = client.post(
        f"/api/v1/public/verify/{TOKEN}/messages",
        json={"content": "my house dey behind the filling station for Tanke"},
    )

    assert response.status_code == 201
    data = response.json()["data"]
    assert data["reply"] == "Which filling station do you mean?"
    assert data["next_action"] == "ask_clarification"
    assert data["conversation_state"] == "NEEDS_CLARIFICATION"
    assert data["conversation_status"] == "active"
    assert data["conversation_complete"] is False
    assert data["clarifications_asked"] == 1
    assert data["language"] == "pcm"
    assert data["fallback_used"] is False

    assert len(repo.conversations) == 1
    conversation = next(iter(repo.conversations.values()))
    assert conversation["current_state"] == "NEEDS_CLARIFICATION"
    assert conversation["language"] == "pcm"

    assert [m["sender"] for m in repo.messages] == ["customer", "assistant"]
    assert repo.messages[0]["content"] == "my house dey behind the filling station for Tanke"
    assert repo.messages[1]["content"] == "Which filling station do you mean?"
    assert repo.messages[1]["language"] == "pcm"

    assert len(repo.ai_events) == 1
    event = repo.ai_events[0]
    assert event["event_type"] == "turn"
    assert event["success"] is True
    assert event["output_data"]["next_action"] == "ask_clarification"
    assert event["output_data"]["reason"]
    assert repo.audit[0].action == "conversation.message"


def test_the_customer_message_is_stored_exactly_as_written(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The model rewrites text in its extraction; the stored customer message does not move."""
    provider = FakeLLMProvider([json.dumps(CLARIFY_PROPOSAL)])
    client, repo = _client(monkeypatch, provider=provider)
    spoken = "  my house dey BIHIND the filling station!!  "

    client.post(f"/api/v1/public/verify/{TOKEN}/messages", json={"content": spoken})

    assert repo.messages[0]["content"] == spoken
    assert repo.ai_events[0]["output_data"]["clues"]["neighbourhood"] == "Tanke"


def test_the_response_never_carries_coordinates(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    provider = FakeLLMProvider([json.dumps(SEARCH_PROPOSAL)])
    client, _ = _client(monkeypatch, provider=provider)

    response = client.post(
        f"/api/v1/public/verify/{TOKEN}/messages",
        json={"content": "Green Valley Restaurant, Tanke, Ilorin"},
    )

    serialised = json.dumps(response.json()).lower()
    for forbidden in ("latitude", "longitude", '"lat"', '"lng"', "coordinates", "geopoint"):
        assert forbidden not in serialised


def test_a_searchable_description_moves_to_searching_location(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    provider = FakeLLMProvider([json.dumps(SEARCH_PROPOSAL)])
    client, repo = _client(monkeypatch, provider=provider)

    response = client.post(
        f"/api/v1/public/verify/{TOKEN}/messages",
        json={"content": "Green Valley Restaurant, Tanke, Ilorin"},
    )

    data = response.json()["data"]
    assert data["next_action"] == "search_location"
    assert data["conversation_state"] == "SEARCHING_LOCATION"
    assert data["clues"]["searchable"] is True
    assert data["clues"]["has_place_anchor"] is True
    event = repo.ai_events[0]
    assert event["output_data"]["state_path"][-1] == "SEARCHING_LOCATION"
    assert "NEEDS_CLARIFICATION" not in event["output_data"]["state_path"]


def test_the_second_turn_knows_a_question_was_already_asked(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    provider = FakeLLMProvider(
        [json.dumps(CLARIFY_PROPOSAL), json.dumps(CLARIFY_PROPOSAL)]
    )
    client, repo = _client(monkeypatch, provider=provider)

    first = client.post(
        f"/api/v1/public/verify/{TOKEN}/messages",
        json={"content": "my house dey behind the filling station for Tanke"},
    )
    second = client.post(
        f"/api/v1/public/verify/{TOKEN}/messages",
        json={"content": "na Total filling station"},
    )

    assert first.json()["data"]["clarifications_asked"] == 1
    assert second.json()["data"]["clarifications_asked"] == 2
    # Same question scripted twice: the orchestrator refuses to ask it again.
    assert second.json()["data"]["reply"] != "Which filling station do you mean?"
    assert len(repo.conversations) == 1
    assert len(repo.messages) == 4
    prompt = provider.calls[1][-1].content
    assert "Which filling station do you mean?" in prompt


def test_budget_exhausted_escalates_instead_of_asking_again(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo = FakeRepository()
    provider = FakeLLMProvider([json.dumps(CLARIFY_PROPOSAL)])
    client, repo = _client(monkeypatch, provider=provider, repo=repo)
    client.post(f"/api/v1/public/verify/{TOKEN}/messages", json={"content": "first"})
    conversation = next(iter(repo.conversations.values()))
    for _ in range(2):
        repo.ai_events.append(
            {
                "id": str(uuid4()),
                "conversation_id": conversation["id"],
                "event_type": "turn",
                "output_data": {"next_action": "ask_clarification"},
            }
        )
    conversation["current_state"] = "NEEDS_CLARIFICATION"

    response = client.post(
        f"/api/v1/public/verify/{TOKEN}/messages", json={"content": "third time"}
    )

    data = response.json()["data"]
    assert data["next_action"] == "escalate"
    assert data["conversation_state"] == "ESCALATED"
    assert data["clarifications_asked"] == 3
    assert repo.conversations[conversation["id"]]["status"] == "active"


def test_a_provider_failure_is_stored_and_answered_with_a_template(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    provider = FakeLLMProvider([LLMProviderUnavailableError("connection refused")])
    client, repo = _client(monkeypatch, provider=provider)

    response = client.post(
        f"/api/v1/public/verify/{TOKEN}/messages",
        json={"content": "my house dey behind the filling station"},
    )

    assert response.status_code == 201
    data = response.json()["data"]
    assert data["fallback_used"] is True
    assert data["next_action"] == "ask_clarification"
    assert data["conversation_state"] == "NEEDS_CLARIFICATION"
    assert data["reply"]
    assert [m["sender"] for m in repo.messages] == ["customer", "assistant"]
    event = repo.ai_events[0]
    assert event["success"] is False
    assert event["error_code"].startswith("llm_error")


def test_no_provider_configured_still_records_the_message(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client, repo = _client(
        monkeypatch, provider=LLMProviderUnavailableError("no API key configured")
    )

    response = client.post(
        f"/api/v1/public/verify/{TOKEN}/messages",
        json={"content": "behind the yellow gate"},
    )

    assert response.status_code == 201
    data = response.json()["data"]
    assert data["fallback_used"] is True
    assert data["provider"] is None
    assert len(repo.messages) == 2
    assert repo.ai_events[0]["success"] is False


def test_a_retried_request_with_the_same_idempotency_key_returns_the_first_turn(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    provider = FakeLLMProvider([json.dumps(CLARIFY_PROPOSAL)])
    client, repo = _client(monkeypatch, provider=provider)
    body = {"content": "my house dey behind the filling station for Tanke"}
    headers = {"Idempotency-Key": "turn-1"}

    first = client.post(
        f"/api/v1/public/verify/{TOKEN}/messages", json=body, headers=headers
    )
    second = client.post(
        f"/api/v1/public/verify/{TOKEN}/messages", json=body, headers=headers
    )

    assert first.status_code == 201
    assert second.status_code == 201
    assert len(provider.calls) == 1
    assert len(repo.messages) == 2
    assert len(repo.ai_events) == 1
    assert second.json()["data"]["duplicate"] is True
    assert second.json()["data"]["reply"] == first.json()["data"]["reply"]
    assert (
        second.json()["data"]["assistant_message_id"]
        == first.json()["data"]["assistant_message_id"]
    )


def test_the_ai_event_keeps_the_decision_and_not_the_message_text(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    provider = FakeLLMProvider([json.dumps(CLARIFY_PROPOSAL)])
    client, repo = _client(monkeypatch, provider=provider)

    client.post(
        f"/api/v1/public/verify/{TOKEN}/messages",
        json={"content": "my house dey behind the filling station for Tanke"},
    )

    stored = json.dumps(repo.ai_events[0])
    assert "Which filling station do you mean?" not in stored
    assert "filling station for Tanke" not in stored
    assert "reply" not in repo.ai_events[0]["output_data"]


def test_a_retry_reads_the_reply_back_from_the_messages_table(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The reply is not in ai_events, so a replay must find it in messages or start fresh."""
    provider = FakeLLMProvider(
        [json.dumps(CLARIFY_PROPOSAL), json.dumps(CLARIFY_PROPOSAL)]
    )
    client, repo = _client(monkeypatch, provider=provider)
    body = {"content": "my house dey behind the filling station for Tanke"}
    headers = {"Idempotency-Key": "turn-1"}
    first = client.post(
        f"/api/v1/public/verify/{TOKEN}/messages", json=body, headers=headers
    )
    repo.messages = [
        m for m in repo.messages if m["id"] != first.json()["data"]["assistant_message_id"]
    ]

    second = client.post(
        f"/api/v1/public/verify/{TOKEN}/messages", json=body, headers=headers
    )

    assert second.status_code == 201
    assert second.json()["data"]["duplicate"] is False
    assert len(provider.calls) == 2


def test_another_kind_of_ai_event_cannot_replay_a_turn(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    provider = FakeLLMProvider(
        [json.dumps(CLARIFY_PROPOSAL), json.dumps(CLARIFY_PROPOSAL)]
    )
    client, repo = _client(monkeypatch, provider=provider)
    body = {"content": "my house dey behind the filling station for Tanke"}
    first = client.post(
        f"/api/v1/public/verify/{TOKEN}/messages", json=body, headers={"Idempotency-Key": "turn-1"}
    )
    repo.ai_events[0]["event_type"] = "voice_turn"

    second = client.post(
        f"/api/v1/public/verify/{TOKEN}/messages", json=body, headers={"Idempotency-Key": "turn-1"}
    )

    assert first.status_code == 201
    assert second.json()["data"]["duplicate"] is False
    assert len(provider.calls) == 2


def test_two_different_keys_are_two_turns(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    provider = FakeLLMProvider(
        [json.dumps(CLARIFY_PROPOSAL), json.dumps(CLARIFY_PROPOSAL)]
    )
    client, repo = _client(monkeypatch, provider=provider)
    body = {"content": "my house dey behind the filling station for Tanke"}

    client.post(
        f"/api/v1/public/verify/{TOKEN}/messages", json=body, headers={"Idempotency-Key": "a"}
    )
    second = client.post(
        f"/api/v1/public/verify/{TOKEN}/messages", json=body, headers={"Idempotency-Key": "b"}
    )

    assert second.json()["data"]["duplicate"] is False
    assert len(repo.messages) == 4
    assert len(provider.calls) == 2


def test_the_transcript_comes_back_in_order(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    provider = FakeLLMProvider([json.dumps(CLARIFY_PROPOSAL)])
    client, _ = _client(monkeypatch, provider=provider)
    client.post(
        f"/api/v1/public/verify/{TOKEN}/messages",
        json={"content": "my house dey behind the filling station for Tanke"},
    )

    response = client.get(f"/api/v1/public/verify/{TOKEN}/messages")

    assert response.status_code == 200
    data = response.json()["data"]
    assert [m["sender"] for m in data["messages"]] == ["customer", "assistant"]
    assert data["current_state"] == "NEEDS_CLARIFICATION"
    assert data["conversation_complete"] is False
    assert data["language"] == "pcm"


def test_the_transcript_is_404_before_anyone_speaks(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client, _ = _client(monkeypatch, provider=FakeLLMProvider())

    response = client.get(f"/api/v1/public/verify/{TOKEN}/messages")

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "NOT_FOUND"


def test_a_confirmed_destination_takes_no_more_messages(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client, _ = _client(
        monkeypatch,
        provider=FakeLLMProvider(),
        ctx=_ctx(verification_status="confirmed", session_status="confirmed"),
    )

    response = client.post(
        f"/api/v1/public/verify/{TOKEN}/messages", json={"content": "one more thing"}
    )

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "CONFLICT"


@pytest.mark.parametrize("session_status", ["expired", "failed", "confirmed"])
def test_a_closed_session_takes_no_more_messages(
    monkeypatch: pytest.MonkeyPatch, session_status: str
) -> None:
    client, repo = _client(
        monkeypatch,
        provider=FakeLLMProvider(),
        ctx=_ctx(session_status=session_status),
    )

    response = client.post(
        f"/api/v1/public/verify/{TOKEN}/messages", json={"content": "hello"}
    )

    assert response.status_code == 409
    assert repo.conversations == {}


def test_the_session_moves_to_collecting_information_on_the_first_message(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    provider = FakeLLMProvider([json.dumps(CLARIFY_PROPOSAL)])
    client, repo = _client(monkeypatch, provider=provider)

    client.post(f"/api/v1/public/verify/{TOKEN}/messages", json={"content": "Tanke"})

    assert repo.session_patches == [{"session_status": "collecting_information"}]


def test_a_session_already_collecting_is_not_patched_again(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    provider = FakeLLMProvider([json.dumps(CLARIFY_PROPOSAL)])
    client, repo = _client(
        monkeypatch, provider=provider, ctx=_ctx(session_status="collecting_information")
    )

    client.post(f"/api/v1/public/verify/{TOKEN}/messages", json={"content": "Tanke"})

    assert repo.session_patches == []


def test_empty_and_oversized_messages_are_refused(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client, repo = _client(monkeypatch, provider=FakeLLMProvider())

    empty = client.post(f"/api/v1/public/verify/{TOKEN}/messages", json={"content": ""})
    huge = client.post(
        f"/api/v1/public/verify/{TOKEN}/messages", json={"content": "x" * 1001}
    )

    assert empty.status_code == 422
    assert huge.status_code == 422
    assert repo.messages == []


def test_an_unknown_input_type_is_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    client, _ = _client(monkeypatch, provider=FakeLLMProvider())

    response = client.post(
        f"/api/v1/public/verify/{TOKEN}/messages",
        json={"content": "hello", "input_type": "smoke_signal"},
    )

    assert response.status_code == 422

# LLM adapter, orchestrator and conversation route (T-012, T-011)

**Status:** implementation note, T-012 on 2026-12-19, conversation route added by T-011 on
2026-12-20
**Code:** `apps/api/app/integrations/llm/`, `apps/api/app/domain/location_extraction.py`,
`apps/api/app/domain/next_actions.py`, `apps/api/app/domain/orchestrator.py`,
`apps/api/app/domain/prompts.py`, `apps/api/app/domain/conversation.py`
**Routes:** `POST /api/v1/addresses/extract` (vendor callers, read-only) and
`POST|GET /api/v1/public/verify/{token}/messages` (customer, scoped token)

## 1. Provider

`LLMProvider` (`apps/api/app/integrations/llm/base.py`) is the only thing business code
talks to. Two methods, as in ADR-002:

- `generate_structured(messages, response_model, temperature, timeout_s)` returns a
  validated Pydantic object plus raw text, usage, latency and `repair_attempts`.
- `generate_text(messages, language, timeout_s)` returns plain text.

Normalised errors: `LLMAuthenticationError`, `LLMRateLimitError(retry_after_s)`,
`LLMTimeoutError`, `LLMSchemaValidationError`, `LLMProviderUnavailableError`.

Providers implement only `_completion` (one HTTP round trip). Parsing, validation and the
single repair retry live in the base class, so every provider gets the same behaviour.

| Provider | Status | Notes |
|---|---|---|
| `deepseek` | approved and live | `https://api.deepseek.com/chat/completions`, key supplied by the owner 2026-12-19, model `deepseek-flash`. OpenAI-compatible, `response_format: json_object`. |
| `fake` | test only | deterministic scripted answers; refused when `APP_ENV=production` |
| `awaari` / `awarri` | not built | registry returns a clear "not enabled yet" error; needs base URL, model and key from ADR-002 |

Retries: `429`, `5xx` and connection errors, at most `max_retries` (default 2), with
exponential backoff and jitter, or `Retry-After` when the provider sends it. Timeouts are
not retried: a retry would double the wait the customer already sat through.

### Repair

`json_object` mode is not a guarantee. If the first answer does not parse or does not
validate, the provider is asked once more with the bad answer and a short problem summary
appended (temperature 0). A second failure raises `LLMSchemaValidationError`. Observed on
the live model: roughly one answer in ten comes back as prose instead of JSON, and the
repair fixes it every time so far.

## 2. Extraction schema

`AddressExtraction` follows section 5.2 of the AI architecture document: `language`,
`original_text`, `structured_address` (`state`, `city`, `neighbourhood`, `street`,
`landmarks`, `directions`), `missing_information`, `requires_clarification`, `confidence`.

Three properties are enforced by the schema, not the prompt:

1. **No coordinate field exists.** A response that adds `latitude`, `longitude`, `lat`,
   `lng`, `lon`, `coordinates`, `geopoint`, `geolocation` or `gps` at any depth is
   rejected. The check runs on the raw JSON before unknown fields are dropped.
2. **`original_text` is overwritten.** `locked_to_message()` replaces whatever the model
   transcribed with the customer's actual message, so the immutable
   `addresses.original_description` cannot be rewritten by a model.
3. **Flags must agree.** `requires_clarification=true` with no `missing_information` gets a
   generic reason; a non-empty `missing_information` forces the flag on.

`StructuredAddress.is_searchable()` is true when there is anything to search for.
`has_place_anchor()` is stricter: a city, area or street. A landmark alone ("the yellow
gate") does not anchor a search.

## 3. Orchestrator

`plan_turn(context, proposal)` is pure and takes the model's `TurnProposal` or `None`.
`run_turn(provider, context, message)` builds the prompt, calls the model, and returns the
plan. A provider failure never raises: it degrades to a template clarification, or to
escalation once the clarification budget is spent.

Rules, in order:

1. A closed conversation (`VERIFIED`, `COMPLETED`, `FAILED`) stays closed.
2. `MAX_CLARIFICATION_QUESTIONS = 3`. Once three questions have been asked, the next
   message escalates instead of asking again.
3. Backend-only actions from the model (`present_candidate`, `await_confirmation`,
   `complete_verification`) are refused and replaced with a deterministic action; the
   refusal is recorded as `backend_only_action_refused:<action>`.
4. `search_location` requires that the model itself does not want clarification and that
   the extraction has a place anchor. Otherwise the turn asks a clarification question.
5. `escalate` is deferred on the very first turn (before any question was asked).
6. `end_conversation` closes the reply but does not move the conversation state: the AI
   actor is not allowed to target `COMPLETED`.
7. Replies that claim confirmation or print a coordinate pair are replaced with the
   template for that action. This is a filter over prose, not a proof; the confirm endpoint
   is still the only writer of a confirmed address.

State movement uses the existing machine (`app.domain.verification`). The path is the
shortest documented route from the current state, with the AI actor used only for the
final step when the target is in `AI_ALLOWED_CONVERSATION_TARGETS`. `state_path` is
returned so the caller applies exactly those transitions.

`TurnPlan` carries no coordinate field.

## 4. Conversation route (T-011)

`POST /api/v1/public/verify/{token}/messages` (body `{"content": str, "input_type":
"text"}`) and `GET /api/v1/public/verify/{token}/messages`. The token in the path is the
whole credential; no account is involved.

One turn, in order:

1. Refuse a confirmed address or a closed session (409).
2. Find the session's active conversation, or create it on the first message
   (`conversations`, one per verification session, channel `web`, language from the
   customer's preference).
3. Store the customer's message exactly as written.
4. `run_turn` over the customer message, with `clarifications_asked` and the previous
   assistant lines loaded from `ai_events` and `messages` so the budget and repeat
   detection survive a restart.
5. Move `conversations.current_state` to `plan.conversation_state` and set `status`
   (`active`, `completed` for VERIFIED/COMPLETED, `failed` for FAILED). `ESCALATED` stays
   active: a human still has to finish it.
6. Store the assistant reply and an `ai_events` row with provider, model, latency,
   `next_action`, `state_path`, `reason` and the clues. No message text is copied into
   `ai_events`.
7. Advance `verification_sessions.session_status` from `pending` to
   `collecting_information` on the first message, and write a `conversation.message`
   audit row (which the database keeps append only).

`Idempotency-Key` is optional. A repeat of a key already recorded returns the stored turn
with `duplicate: true`, writes nothing and does not call the model.

The response carries `next_action` and the textual `clues` (state, city, neighbourhood,
street, landmarks, directions, `searchable`, `has_place_anchor`) and never a coordinate.
When `next_action` is `search_location` the customer screen calls
`POST /api/v1/public/verify/{token}/search` next; that call is T-013's surface and is not
made by this route.

## 5. What is not built yet

- The customer screen for the conversation (T-010). The route works over HTTP; no page
  posts to it yet.
- No persistence of extraction output into `address_landmarks`. That write belongs with
  T-013 when the candidate search consumes it.
- The orchestrator prompt sends the asked questions as text in one user turn rather than
  as a replay of the message history. Fine for short clarifications; revisit if the model
  starts losing context.
- A conversation whose `status` is no longer `active` (completed or failed) is not
  reopened: a new session gets a new conversation.

## 6. How to check it

```bash
# unit tests, no network
cd apps/api && .venv/bin/python -m pytest

# live model, no database, five Nigerian descriptions
apps/api/.venv/bin/python scripts/probe_llm_extraction.py

# HTTP surface (needs DEV_AUTH_BYPASS or a JWT; read-only)
curl -X POST http://localhost:8000/api/v1/addresses/extract \
  -H 'Content-Type: application/json' \
  -d '{"message":"my house dey behind the filling station for Tanke"}'

# one conversation turn against a real verification link (token in the path is the credential)
curl -X POST http://localhost:8000/api/v1/public/verify/<token>/messages \
  -H 'Content-Type: application/json' -H 'Idempotency-Key: turn-1' \
  -d '{"content":"my house dey behind the filling station for Tanke"}'
curl http://localhost:8000/api/v1/public/verify/<token>/messages
```

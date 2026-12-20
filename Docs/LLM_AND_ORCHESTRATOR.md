# LLM adapter and conversation orchestrator (T-012)

**Status:** implementation note for T-012, 2026-12-19
**Code:** `apps/api/app/integrations/llm/`, `apps/api/app/domain/location_extraction.py`,
`apps/api/app/domain/next_actions.py`, `apps/api/app/domain/orchestrator.py`,
`apps/api/app/domain/prompts.py`
**Route:** `POST /api/v1/addresses/extract` (vendor callers, read-only)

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

## 4. What is not built yet

- No conversation route. `POST /api/v1/public/verify/{token}/messages` is T-011; it will
  create the `conversations` and `messages` rows, call `run_turn`, apply `state_path`, and
  write an `ai_events` row with provider, model, latency and token usage.
- No persistence of extraction output into `address_landmarks`. That write belongs with
  T-011/T-013 when the candidate search consumes it.
- The orchestrator prompt sends the asked questions as text in one user turn rather than
  as a replay of the message history. Fine for short clarifications; revisit if the model
  starts losing context.

## 5. How to check it

```bash
# unit tests, no network
cd apps/api && .venv/bin/python -m pytest

# live model, no database, five Nigerian descriptions
apps/api/.venv/bin/python scripts/probe_llm_extraction.py

# HTTP surface (needs DEV_AUTH_BYPASS or a JWT; read-only)
curl -X POST http://localhost:8000/api/v1/addresses/extract \
  -H 'Content-Type: application/json' \
  -d '{"message":"my house dey behind the filling station for Tanke"}'
```

# Wami AI API (`apps/api`)

FastAPI service for Wami AI. It owns business rules, authorisation, verification state
transitions, and all provider calls (LLM, mapping, speech, telephony).

## Run

```bash
uv sync
uv run --no-sync uvicorn app.main:app --reload --port 8000
```

From the repository root, `npm run api:sync` then `npm run api:dev` run the same steps.
`--no-sync` keeps startup fast; drop it if you want uv to reconcile dependencies first.

## Layout

```text
app/
├── main.py                  application factory and middleware
├── core/config.py           environment settings
├── api/v1/router.py         version 1 router composition
├── api/v1/endpoints/        endpoint modules (currently health only)
├── schemas/                 pydantic request and response models
└── tests/                   pytest suite
```

Add directories only when they hold code. `models`, `repositories`, `services`,
`agents`, and `providers` are created as the tasks that own them land.

## Endpoints

| Method | Path | Auth | Notes |
|---|---|---|---|
| GET | `/api/v1/health` | none | Service and dependency readiness, no secrets |

## Tests and checks

```bash
uv run pytest
uv run ruff check .
uv run ruff format --check .
uv run mypy app
```

## Contract rules

- Every response uses the envelope in `app/schemas/common.py`: `{success, message, data, meta}`
  or `{success: false, message, error: {code, details}}`.
- The frontend must never call an LLM, mapping, or telephony provider directly, and no
  service role key may reach the browser.
- `verification_status` and `delivery_status` are separate fields. Never collapse them.
- Only the backend moves a location to `confirmed`, and only after a recorded customer
  confirmation event.

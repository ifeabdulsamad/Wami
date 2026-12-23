# Wámi AI — Development Setup, Environment & Git Workflow Guide

**Status:** Approved Baseline Setup Specification (2026-12-17)  
**Date:** 2026-12-17  
**Applies to:** Project Owner, Antigravity (Windows laptop), and Hermes (WSL)

> **Important:** Commands marked *(Planned)* apply **after** `T-002` initializes `apps/web`, `apps/api`, and `supabase/`. Do **not** run scaffolding or dependency installation until approved.

---

## 1. Confirmed Local Environment Facts (Windows Host)

| Tool | Audit Result | Action / Implication |
|---|---|---|
| `node` | `v22.14.0` installed (`C:\Program Files\nodejs\node.exe`) | Ready for Next.js & npm workspaces |
| `npm` | `11.15.0` installed; **`npm.ps1` blocked** by Windows PowerShell ExecutionPolicy (`UnauthorizedAccess`), while `npm.cmd` and `npx.cmd` work | Use `npm.cmd` / `npx.cmd` in PowerShell, or configure `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` (owner choice) |
| `pnpm` | **Not installed** (`corepack pnpm` failed with `MODULE_NOT_FOUND`) | Resolved by using **npm workspaces** (`ADR-001`) |
| `python` | `3.14.4` installed (`C:\Program Files\PyManager\python.exe`) | Bleeding-edge for some C-extension wheels; use `uv` to pin Python `3.12` or `3.13` in `apps/api` |
| `uv` | `0.12.0` installed (`AppData\Local\hermes\bin\uv.exe`) | Use `uv` as the standard Python toolchain for `apps/api` |
| `supabase` CLI | **Not installed** on Windows PATH | Either install Supabase CLI + run Docker Desktop locally, or connect dev environments to a dedicated hosted Supabase Dev project |
| `docker` | `29.6.2` installed | Available if local Supabase stack is used |
| `git` | `2.54.0.windows.1` installed; `origin` set to `https://github.com/ifeabdulsamad/Wami-AI` | Only `main` exists (`d2a3943`); `integration` must be created |

---

## 2. Git Branching & Commit Workflow

### 2.1 Branch Hierarchy
- `main` — Stable, demo-ready branch. **Never commit directly to `main`.**
- `integration` — Shared integration branch combining reviewed work from Antigravity and Hermes.
- Task branches — Created from latest `integration`:
  - `feat/T-002-monorepo-foundation`
  - `feat/T-005-supabase-auth`
  - `fix/T-014-confirm-idempotency`
  - `test/T-017-multilingual-eval`
  - `docs/reconcile-specs`

### 2.2 Safe Baseline Initialization Procedure *(Run only after Owner Approval)*
1. Verify working tree status (`git status`) — currently `README.md` is modified unstaged and all spec docs + `Docs/` are untracked.
2. Add a root `.gitignore` (excluding `.env`, `.env.*` except `.env.example`, `node_modules/`, `.next/`, `.venv/`, `__pycache__/`, `.pytest_cache/`, `playwright-report/`).
3. Commit the baseline documentation and `.gitignore` cleanly to establish the synced starting state, push `main`, and create `integration`:
   ```bash
   git checkout -b integration
   git push -u origin integration
   ```
4. Never force-push `main` or `integration`. Rebase/merge task branches cleanly and open a Pull Request into `integration`.

### 2.3 Commit Conventions
Use Conventional Commits:
- `feat(api): ...` / `feat(web): ...` / `feat(db): ...`
- `fix(api): ...` / `fix(web): ...`
- `docs: ...` / `test: ...` / `chore(ci): ...`

---

## 3. Environment Configuration & Secret Management

### 3.1 Security Rules
1. **Never** commit `.env`, `.env.local`, or real API keys to Git. Only `.env.example` templates are tracked.
2. **Never** place `SUPABASE_SERVICE_ROLE_KEY`, `SUPABASE_JWT_SECRET`, `VERIFICATION_TOKEN_PEPPER`, `LLM_API_KEY`, `MAPS_API_KEY`, `STT_API_KEY`, `TTS_API_KEY`, or `TELEPHONY_*` inside `NEXT_PUBLIC_*` variables or `apps/web` client code.
3. Use separate Supabase projects and API keys for **local/dev**, **staging/demo**, and **production**.

### 3.2 Planned `apps/web/.env.example`
```env
# Public (safe for browser bundle)
NEXT_PUBLIC_API_BASE_URL=http://localhost:8000/api/v1
NEXT_PUBLIC_SUPABASE_URL=
NEXT_PUBLIC_SUPABASE_ANON_KEY=
NEXT_PUBLIC_MAPS_PUBLIC_TOKEN=
```

### 3.3 Planned `apps/api/.env.example`
```env
# Application
APP_ENV=development
APP_NAME=Wami AI
API_V1_PREFIX=/api/v1
FRONTEND_ORIGIN=http://localhost:3000
VERIFICATION_TOKEN_PEPPER=replace-with-dev-random-secret
VERIFICATION_LINK_TTL_HOURS=24

# Supabase (Server-side only)
SUPABASE_URL=
SUPABASE_SERVICE_ROLE_KEY=
SUPABASE_JWT_SECRET=

# LLM Adapter (Awaari / Awarri primary)
LLM_PROVIDER=awaari
LLM_API_KEY=
LLM_BASE_URL=
LLM_MODEL=
LLM_TIMEOUT_SECONDS=30

# Mapping Adapter (Subject to Owner selection)
MAPS_PROVIDER=google
MAPS_API_KEY=

# Speech & Telephony Adapters (Phase 6 / Voice)
STT_PROVIDER=
STT_API_KEY=
TTS_PROVIDER=
TTS_API_KEY=
TELEPHONY_PROVIDER=
TELEPHONY_API_KEY=
TELEPHONY_API_SECRET=
TELEPHONY_CALLER_ID=
TELEPHONY_WEBHOOK_SECRET=
WEBHOOK_BASE_URL=
```

---

## 4. Planned Developer Setup & Run Commands *(After `T-002` Initialization)*

### 4.1 Frontend (`apps/web` + `packages/api-contracts` via npm workspaces)
- Install dependencies from repo root:
  - Windows PowerShell: `npm.cmd install`
  - WSL / bash / cmd: `npm install`
- Run Next.js dev server: `npm.cmd run dev --workspace=apps/web` (or `npm run dev -w apps/web`)
- Lint & typecheck: `npm.cmd run lint -w apps/web && npm.cmd run typecheck -w apps/web`

### 4.2 Backend (`apps/api` via `uv`)
- Sync environment & pinned Python (`3.12`/`3.13`):
  ```bash
  cd apps/api
  uv sync
  ```
- Run FastAPI dev server:
  ```bash
  uv run uvicorn app.main:app --reload --port 8000
  ```
- Lint, format check, & typecheck:
  ```bash
  uv run ruff check .
  uv run ruff format --check .
  uv run mypy app
  ```

### 4.3 Database (`supabase/`)
- **Option 1 (Local Supabase):** Requires installing `supabase` CLI + running Docker Desktop (`supabase start`, `supabase db reset`).
- **Option 2 (Hosted Dev Project):** Link/push versioned SQL migrations from `supabase/migrations/` to a dedicated non-production Supabase project if `supabase` CLI is run only in Hermes WSL or via GitHub Actions.

---

### 4.4 Quality Gates (`T-003`)

Run every gate locally before opening a PR; CI runs the same commands.

```bash
npm run lint            # eslint (apps/web), flat config
npm run typecheck       # tsc --noEmit (apps/web)
npm test                # vitest run (apps/web)
npm run api:lint        # ruff check app (apps/api)
npm run api:typecheck   # mypy app (apps/api)
npm run api:test        # pytest (apps/api)
npm run db:verify       # migrations, schema checks, RLS checks, seed on local Postgres
```

`.github/workflows/ci.yml` has three jobs: `api` (ruff, mypy, pytest), `web` (typecheck,
lint, vitest, build) and `db` (install Postgres, run `scripts/verify_migrations.sh`). No
job needs a Supabase key, an LLM key or a map key.

Known limits, stated on purpose:

- `react-hooks/set-state-in-effect` is a warning, not an error. Ten screens load data with
  an effect that sets loading state before awaiting. Re-enable the rule and restructure
  those effects when the screens get their first browser pass.
- Playwright E2E (`T-024`) is not in CI yet because the screens are not verified in a
  browser.
- All three jobs ran green on GitHub for the first time on pull request #16 (run 1,
  2026-12-23, 46 seconds), including the `db` job installing Postgres and applying 0001 to 0003.

---

## 5. Testing Strategy

1. **Backend Unit & API Tests (`apps/api` — `uv run pytest`):**
   - Verification & delivery state machine valid/invalid transition tests (`T-009`).
   - Customer verification token generation, hash comparison, expiry, and revocation tests.
   - Multi-tenant and role authorization tests (vendor A vs. vendor B, rider unassigned vs. assigned, customer token scoped access).
   - LLM & Mapping adapter tests using deterministic fake/mocked provider responses (validating malformed JSON, timeouts, and zero-candidate handling).
   - Webhook signature verification & duplicate-event idempotency tests.
2. **Frontend Tests (`apps/web` — `vitest` & `playwright`):**
   - Component tests for unverified dashed vs. confirmed Emerald semantic separation.
   - Playwright responsive E2E tests at `390x844` (mobile) and `1280x800` (desktop) covering Vendor → Customer → Rider flows.
3. **Multilingual AI Evaluation Suite (`apps/api/tests/eval/`):**
   - Versioned dataset across `en`, `yo`, `pcm`, and `ha` testing landmark extraction, missing-info detection, Yoruba diacritic preservation, and `0` fabricated coordinates.
4. **CI Gate (`.github/workflows/ci.yml`):**
   - Runs automatically on PRs to `integration` and `main` without requiring live external provider secrets (using fake/stubbed provider adapters for unit/API suites).

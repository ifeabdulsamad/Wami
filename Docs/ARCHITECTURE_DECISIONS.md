# Wámi AI — Architecture Decisions Record (ADR)

**Status:** Approved by Project Owner (2026-12-17)  
**Date:** 2026-12-17  
**Scope:** Monorepo layout, LLM abstraction, Mapping strategy, Voice/Telephony MVP boundary, Auth/Tenancy, UI scope, and Git workflow.

> Open conflicts found after this record was approved, plus the 2026-12-18 scope reset, are
> proposed in [`ADR-008-scope-reset-and-open-conflicts.md`](./ADR-008-scope-reset-and-open-conflicts.md).
> ADR-008 item D-7 proposes moving voice out of the MVP, which supersedes ADR-004 item 1 if approved.

> **Legend used throughout this document:**
> - **Confirmed fact:** Directly observed in the repository, local toolchain, or verified official provider documentation.
> - **Existing project requirement:** Mandated by `AGENTS.md`, `PRD.md`, `technical-architecture.md`, `Database schema.md`, `API specification and integration.md`, `UI.md`, or `responsive-specs.md`.
> - **Recommended decision:** Proposed engineering resolution to reconcile conflicts.
> - **Decision requiring project owner approval:** Explicit sign-off needed before implementation begins.

---

## ADR-001: Monorepo Architecture & Package Management

### Confirmed Facts
- The repository currently contains zero application code, `package.json`, `pyproject.toml`, `supabase/`, or `.github/workflows/`.
- Verified local Windows host tools: `node v22.14.0`, `npm.cmd 11.15.0` (`npm.ps1` blocked by PowerShell ExecutionPolicy), `python 3.14.4`, `uv 0.12.0`, `docker 29.6.2`, `git 2.54.0`. `pnpm` and `supabase` CLI are **not installed** on the Windows host, and `corepack pnpm` fails with `MODULE_NOT_FOUND`.
- Existing docs propose 4 conflicting layouts (`apps/web` + `services/api` in `README.md`; `apps/web` + `apps/api` in `technical-architecture.md` and `IMplimentation roadmap.md`; `frontend/` + `backend/` in `ARCHITECTURE.md` and `UI.md`).

### Existing Project Requirements
- Frontend: Next.js + TypeScript + Tailwind CSS (`AGENTS.md`, `PRD.md`).
- Backend: Python + FastAPI (`AGENTS.md`, `PRD.md`).
- Database & Auth: Supabase (`AGENTS.md`, `PRD.md`).
- Owner directive: Use `apps/web`, `apps/api`, `packages/api-contracts`, `supabase`, and `Docs`; use **npm workspaces** initially unless a concrete blocker exists; manage Python independently via `pyproject.toml`.

### Recommended Decision
Adopt the following canonical monorepo directory structure:

```text
Wami-AI/
├── .github/
│   └── workflows/               # CI checks (lint, typecheck, pytest, vitest/playwright)
├── apps/
│   ├── web/                     # Next.js (App Router, TypeScript, Tailwind CSS)
│   │   ├── src/
│   │   │   ├── app/             # Route groups: (marketing), (auth), (vendor), (rider), (admin), verify/[token]
│   │   │   ├── components/      # Shared UI & domain components (brand, layout, delivery, conversation, maps, feedback)
│   │   │   ├── features/        # Domain hooks/queries/view-models
│   │   │   ├── lib/             # API client, Supabase browser/server helpers, validation, tokens
│   │   │   └── types/           # Frontend types consuming @wami/api-contracts
│   │   ├── public/
│   │   ├── package.json
│   │   └── .env.example
│   └── api/                     # Python FastAPI modular monolith
│       ├── app/
│       │   ├── main.py          # FastAPI entrypoint, CORS, exception handlers, /health
│       │   ├── api/v1/          # Versioned HTTP routers
│       │   ├── core/            # Settings, JWT/token security, RBAC permissions, rate-limiting, errors
│       │   ├── domain/          # Deterministic business logic & state machines (verification, delivery, assignments)
│       │   ├── intelligence/    # Central AI orchestrator, prompts, tools, structured schemas
│       │   ├── integrations/    # Provider adapters: llm/, maps/, speech/, telephony/
│       │   ├── repositories/    # Supabase / PostgreSQL data access
│       │   └── schemas/         # Pydantic request/response contracts
│       ├── tests/               # Pytest unit, API, security/isolation, and AI eval tests
│       ├── pyproject.toml       # Independent Python dependency & Python version pinning (uv)
│       └── .env.example
├── packages/
│   └── api-contracts/           # Shared OpenAPI schema export & generated TypeScript types
│       └── package.json
├── supabase/
│   ├── config.toml
│   ├── migrations/              # Ordered SQL migrations + RLS policies
│   ├── seed.sql                 # Synthetic Kwara/Ilorin demo seed data
│   └── tests/                   # pgTAP / RLS isolation tests
├── Docs/                        # Authoritative specifications, decision records, & UI references
│   ├── ARCHITECTURE_DECISIONS.md
│   ├── SPECIFICATION_RECONCILIATION.md
│   ├── PROVIDER_EVALUATION.md
│   ├── IMPLEMENTATION_SEQUENCE.md
│   ├── DEVELOPMENT_SETUP.md
│   └── Design/                  # Frozen UI specs, HTML prototypes, and PNG mockups
├── AGENTS.md
├── state.md
├── README.md
├── package.json                 # Root npm workspaces manifest ("workspaces": ["apps/web", "packages/*"])
├── .env.example                 # Root reference index (no secrets)
└── .gitignore
```

- **JS Workspace Manager:** Use **npm workspaces** (`npm.cmd` on Windows PowerShell or `npm` in WSL/cmd). No concrete technical blocker prevents npm workspaces for `apps/web` + `packages/api-contracts`; it eliminates the missing `pnpm` blocker immediately.
- **Python Environment:** Keep `apps/api/pyproject.toml` independent from npm workspaces, managed via `uv`, and pin `requires-python = ">=3.12,<3.14"` (creating a `.python-version` of `3.12` or `3.13` via `uv`) to avoid Python 3.14.4 wheel build failures for FastAPI/Pydantic/database drivers.

### Decisions Requiring Project Owner Approval
- Approve pinning Python `3.12` or `3.13` in `apps/api/pyproject.toml` via `uv` instead of using global Python `3.14.4`.
- Confirm whether existing root `.md` specifications should remain at the repository root (referenced from `Docs/`) to avoid breaking links, or be consolidated into `Docs/` in a dedicated cleanup PR.

---

## ADR-002: AI Orchestration Pattern & LLM Provider Abstraction

### Confirmed Facts
- `Wami.pdf` (pp. 4–5) describes five separate AI agents, whereas `PRD.md` (§8), `ARCHITECTURE.md` (§6.1), and `AI AGENT ARCHITECTURE AND TOOL SPECIFICATIONS.md` (§2.1) mandate **one central orchestrator** with deterministic Python tools.
- `AI AGENT ARCHITECTURE AND TOOL SPECIFICATIONS.md` designates `Awaari` (referring to Nigerian AI provider **Awarri**, `awarri.com`, creator of **N-ATLaS**), whereas `AGENTS.md` and `state.md` state no LLM provider is finalized without capability verification.

### Existing Project Requirements
- LLM output is untrusted: FastAPI validates all structured JSON via Pydantic and owns all state transitions (`AGENTS.md` §3, §5; `technical-architecture.md` §6.4, §7.4).
- LLM must never verify a location, invent coordinates/landmarks, or leak cross-customer context.
- Support `en`, `yo`, `pcm`, and `ha` without losing diacritics (Yoruba tone marks) or original customer text.

### Recommended Decision
1. **Single Central Orchestrator:** Formally adopt the **central orchestrator + deterministic backend tools** architecture (`PRD.md` / `WAMI-AI-003`) and treat `Wami.pdf`'s 5-agent wording as conceptual decomposition only.
2. **Provider-Agnostic `LLMProvider` Interface:** Implement `apps/api/app/integrations/llm/base.py` defining:
   - `generate_structured(messages, response_model: type[BaseModel], temperature=0.1, timeout_s=30) -> StructuredLLMResult`
   - `generate_reply(messages, language, timeout_s=30) -> TextLLMResult`
   - Normalized provider errors (`LLMAuthError`, `LLMRateLimitError`, `LLMTimeoutError`, `LLMSchemaError`, `LLMUnavailableError`).
3. **Awarri (`AwaariProvider`) Primary Adapter + Validation Guard:**
   - Implement `AwaariProvider` using an OpenAI-compatible HTTP client (`httpx`) configured exclusively via environment variables (`LLM_PROVIDER`, `AWARRI_API_KEY` / `AWAARI_API_KEY`, `AWARRI_BASE_URL`, `AWARRI_MODEL`).
   - Do **not** depend on native function calling or guaranteed server-side `json_schema` enforcement; parse and validate outputs in Python with Pydantic v2, performing at most 1 bounded repair retry before falling back to a safe clarification prompt or human escalation (`needs_review`).

### Decisions Requiring Project Owner Approval
- Supply/verify the exact **Awarri API credentials, base URL, model ID, and structured-output/rate-limit documentation** for the project's account (see `Docs/PROVIDER_EVALUATION.md`), or approve a secondary fallback provider (e.g., OpenAI/Gemini) behind `LLMProvider` if Awarri hosted access is unavailable for the hackathon.

**Update 2026-12-19 (T-012):** the owner supplied a DeepSeek key, so DeepSeek is the
approved fallback provider behind `LLMProvider` (`LLM_PROVIDER=deepseek`,
`https://api.deepseek.com`, `deepseek-flash`). The Awarri adapter is still unbuilt and the
registry refuses it with a clear message until its base URL, model and key arrive. See
`Docs/LLM_AND_ORCHESTRATOR.md`.

---

## ADR-003: Mapping Provider Strategy & Compliance Boundary

### Confirmed Facts
- `technical-architecture.md` and `AGENTS.md` list **Mapbox** as an unconfirmed candidate; `Wami.pdf` lists **Google Maps / OSM**; `Docs/Design/UI.md` cites Mapbox examples.
- Provider Terms of Service differ sharply on caching/storing coordinates (`Database schema.md` stores `location_candidates` and confirmed `addresses.latitude`/`longitude`):
  - **Mapbox** *Temporary Geocoding* prohibits database persistence; *Permanent Geocoding* (`~$5/1,000`) is required to store results.
  - **Google Maps Platform** prohibits caching/storing raw geocodes or place metadata in a database (only `place_id` may be cached, though user-confirmed delivery locations have specific allowances/risks).
  - **OpenStreetMap / Nominatim** permits persistence with ODbL attribution, but public Nominatim is capped at **1 req/sec** and forbids autocomplete.

### Existing Project Requirements
- Location services return candidate places or coordinates; they never establish customer intent (`AGENTS.md` §5).
- Coordinates must remain `NULL` until legitimate provider evidence or consented GPS + explicit customer confirmation exists (`Database schema.md` §4.6).
- UI must remain decoupled from a specific map vendor (`UI.md` §9).

### Approved Decision
1. Define a backend `MapsProvider` interface (`search_candidates(query_clues, region="NG", bias_bbox=...)`, `reverse_geocode(lat, lon)`) and render interactive candidate pins on the frontend using **MapLibre GL JS** behind a `<LocationMap />` wrapper.
2. **Primary MVP Provider:** **Google Maps Places API (New) + Geocoding API** (`regionCode=NG`, strict Field Masks), enforcing Google Maps Platform caching terms:
   - Store `provider = 'google'` and `provider_place_id = <place_id>` permanently.
   - Enforce a **30-calendar-day TTL** (`coords_expires_at`) on geocoder-derived `latitude`/`longitude` cached in `location_candidates` and `addresses` (refreshing via `place_id` when older than 30 days).
   - Store **customer-supplied GPS coordinates** (`source = 'customer_gps'`) permanently upon confirmation, clearly distinguished from provider-derived coordinates.
3. **Dev/Test Fallback:** Include an **OSM/Nominatim adapter** (≤1 req/s) for offline/no-key local testing.

---

## ADR-004: Voice, Telephony & Location Verification Continuity

### Confirmed Facts
- `PRD.md` (§3.2, §6.1D, §17) and `Wami.pdf` (§5, §12–13) make an **AI-powered outbound phone call** Wámi AI's signature demonstration experience.
- `IMplimentation roadmap.md` (§1, §7) and `vertical-slice-implementation-plan.md` (§6) require the **core address intelligence and customer confirmation workflow to work via text/web independently of voice**, so a failed/unavailable call never breaks the product.
- `Wami.pdf` cites `Voicebip` (no verifiable public telephony API exists under that name; likely **Infobip**).

### Existing Project Requirements
- **One conversation engine:** Voice calls and web chat must drive the exact same conversation state machine and verification rules (`technical-architecture.md` §2.3, §9).
- **Do not silently replace phone verification with text-only verification**, and never confuse call completion (`call_status`) with location confirmation (`verification_status`).
- Call recording must be disabled by default and comply with consent and NDPA 2023 rules (`PRD.md` §10.4; `ARCHITECTURE.md` §11.5).

### Approved Decision
1. **Voice Scope for Hackathon MVP:** Voice calling **IS required inside the Hackathon MVP** (`PRD.md` §3.2, `FR-014`). It is **not deferred** out of MVP; instead, it is sequenced cleanly **immediately after** the shared Conversation Orchestrator & Verification Engine is operational so both web and voice execute identical domain rules.
2. **Preferred Telephony Provider:** **Africa's Talking** (sandbox evaluation first; live Nigerian calling requirements documented separately without assuming sandbox success proves live PSTN behavior).
3. **Required Telephony Capabilities:**
   - Programmatic outbound calling to Nigerian numbers (`+234...`).
   - Authenticated/secret-verified webhook callbacks (`call.initiated`, `ringing`, `answered`, `completed`, `failed`, `no_answer`, `busy`).
   - Audio playback (`<Play>` / TTS) + speech/DTMF capture (`<GetDigits>` / STT) wired to the shared orchestrator.
4. **Call Interruption & Failure Handling:**
   - Every outbound call links to a `verification_session_id` and `conversation_id`.
   - On `busy`, `no_answer`, `failed`, `dropped` (hang-up before confirmation), or `low_asr_confidence`, FastAPI sets `voice_calls.call_status = 'failed' | 'incomplete'`, preserves `verification_sessions` and all captured landmarks, and automatically surfaces the scoped `/verify/{token}` web link fallback.
5. **How Voice Connects to Customer Confirmation:**
   - *Hybrid Call + Visual Link (Default):* AI clarifies landmarks over the call, searches candidates, sends `/verify/{token}`, and the customer confirms on mobile web.
   - *In-Call Confirmation:* Only on explicit customer confirmation (DTMF/readback of an unambiguous candidate), logged with `confirmed_by_channel`. `call_status = completed` never auto-confirms an address.

---

## ADR-005: Authentication, Multi-Tenancy & Scoped Customer Tokens

### Confirmed Facts
- `Database schema.md` models `profiles -> vendors` (1:1) and roles `vendor | rider | admin`, whereas `technical-architecture.md` lists `Vendor owner`, `Vendor staff`, `Rider`, `Customer`, `Platform administrator`.
- `customers` table in `Database schema.md` lacks `vendor_id`.
- `API specification and integration.md` requires Supabase JWT on all endpoints, leaving unauthenticated customer `/verify/[token]` links unspecified.

### Existing Project Requirements
- Customers must verify locations via a secure, scoped, expiring link without creating a platform account (`PRD.md` §6.1A, §7.2; `technical-architecture.md` §13).
- Vendors must never see another vendor's deliveries or customers; riders must see only assigned deliveries (`AGENTS.md` §3, §7).

### Recommended Decision
1. **MVP Tenancy Model:** Keep **`profiles -> vendors` (1:1)** for MVP to match `Database schema.md` and the `Vendor Registration` / `Vendor Settings` UI screens, while adding **`customers.vendor_id` FK** so customer records are strictly tenant-isolated via RLS and FastAPI. (`organisation_members` can be added post-MVP without breaking `vendor_id` ownership on deliveries/customers).
2. **Customer Verification Token Security:** Issue a CSPRNG 32-byte (`256-bit`) opaque token (`wami_vrf_<urlsafe>`) per `verification_session`. Store only `SHA-256(token + server_pepper)` in `verification_sessions.token_hash` with `expires_at` (default 24h) and `revoked_at`. Customer endpoints (`/api/v1/public/verify/{token}/*`) accept the token, validate hash + expiry + session state, and restrict reads/writes strictly to that single session's minimum non-sensitive context (delivery reference, vendor business name, masked/first name, conversation, candidates).

### Decisions Requiring Project Owner Approval
- Confirm **1:1 `profiles -> vendors`** for MVP (deferring multi-staff vendor teams to post-MVP).
- Approve the **24-hour default expiration** and **`SHA-256` hashed opaque token** design for customer `/verify/{token}` sessions.

---

## ADR-006: UI Implementation Scope & Screen Freezing

### Confirmed Facts
- `Docs/Design/` contains 9 HTML prototypes and 5 PNG mockups (14 assets); Screen #1 (`Landing Page`) is specified in `UI.md` and `responsive-specs.md` but its PNG is missing from `Docs/Design/`.
- `vendor_deliveries_list`, `vendor_delivery_detail`, `verification_history`, and `vendor_settings` omit the `Customers` link present in early `vendor_dashboard_0e3704.png`.
- `admin_dashboard/code.html` exists and is fully prototyped.

### Existing Project Requirements
- Preserve the 15 frozen screen designs, `responsive-specs.md`, and Balanced African Identity design system (`Plus Jakarta Sans`, `Manrope`, `Fira Code`, `#123C32`, `#168568`, `#FAF8F2`, `#D9A441`, `#C87553`).
- Do not reintroduce `Customers` into vendor navigation.
- Keep `Admin Dashboard` in product scope.

### Approved Decision
- **All 15 screens remain in scope**, sequenced across core MVP and oversight/public completion:
  - **Core MVP Flow (13 operational screens + Voice UI):**
    - Auth: `Authentication (Sign In)`, `Vendor Registration`
    - Vendor: `Vendor Dashboard`, `Create Delivery`, `Vendor Deliveries List`, `Vendor Delivery Detail`, `Verification History`, `Vendor Settings` (with `Customers` link omitted)
    - Customer: `Customer Verification Intro (1/4)`, `Customer Conversation (2/4)`, `Location Confirmation (3/4)`, `Verification Success (4/4)`
    - Rider: `Rider Delivery` (plus assigned deliveries list route `/rider/deliveries`)
    - Voice controls: Call initiation, live call status, and text-fallback UI inside `Vendor Delivery Detail` & `Create Delivery` Step 3
  - **Platform Oversight & Public Entry (2 remaining MVP screens):**
    - `Admin Dashboard` (`admin_dashboard/code.html` wired to `/api/v1/admin/*` — stays in product scope)
    - `Landing Page` (implemented directly from `Docs/Design/UI.md` SCREEN 01 and approved design tokens because `landing-page-39979f.png` is missing)

---

## ADR-007: Git Branching & Repository Baseline

### Confirmed Facts
- Only `main` exists locally and on `origin` (`d2a3943 Initial commit`); `README.md` is modified unstaged; all spec docs and `Docs/` are untracked.

### Existing Project Requirements
- `main` is stable (never commit directly to `main`); `integration` is the shared branch between Antigravity (laptop) and Hermes (WSL); feature work uses `feat/*`, `fix/*`, `test/*`, `docs/*` branches and PRs into `integration` (`AGENTS.md` §8; `development-workflow-and-agent-coordination.md` §6).

### Recommended Decision
- Once the Project Owner approves this reconciliation pack:
  1. Commit the baseline documentation and `.gitignore` cleanly to establish the synced starting point (via PR or owner-approved baseline commit) and create `integration` from `main`.
  2. All subsequent implementation tasks (`T-002+`) branch from `integration` as `feat/T-XXX-short-name` and merge via PR after checks pass.

### Decisions Requiring Project Owner Approval
- Approve creating the `integration` branch from `main` after committing the baseline documentation and `.gitignore`.

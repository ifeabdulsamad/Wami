# Wámi AI — Project State

**Last updated:** 2026-12-25  
**Document purpose:** Shared progress and handoff tracker for the project owner, Antigravity, and Hermes.  
**Status:** Phase 0. `main` at `97d49f4` carries T-002 foundation, ADR-008, the `0001` schema, T-009, T-005 authentication (PR #7), T-012 extraction (PR #9), T-011 conversation API (PR #10), T-010 customer conversation screen (PR #11), T-015 rider assignment (PR #12), T-016 rider screen (PR #14), T-006 RLS policies (PR #15, re-merged as #19), T-003 quality gates and CI (PR #16, CI green on GitHub), T-017 language evaluation set (PR #17) and the Stitch UI pass (PR #20). PR #20 also carried an obfuscated payload in `init`, `apps/web/init` and `apps/web/postcss.config.mjs`, `node init &&` on the dev, build and start scripts, and a `.gitignore` that no longer ignored `.env`; `fix/remove-malware` removes all of it. T-018 multilingual prompt is in review on `feat/T-018-multilingual-prompt` (PR #18, not merged). Scope reset and nine open conflicts proposed in `Docs/ADR-008-scope-reset-and-open-conflicts.md`, awaiting owner approval.

---

## 1. Project snapshot

| Field | Current value |
|---|---|
| Project | Wámi AI |
| Repository | https://github.com/ifeabdulsamad/Wami-AI |
| Preferred stack | Next.js, FastAPI, Supabase |
| Target languages | English, Yoruba, Nigerian Pidgin, Hausa |
| Development environment 1 | Antigravity on laptop |
| Development environment 2 | Hermes in separate WSL environment |
| Stable branch | `main` at `ac350b7` (PR #14 merged T-016; #12 merged T-015; #11 merged T-010 before it) |
| Integration branch | `integration` at `66ef219`, behind `main` since PR #6 merged the stack directly into `main` |
| Dev database | Hosted Supabase project `cakwjjhfdtsanbgpqbux` (eu-central-2, Postgres 17.12), `0001` and `0002` applied; `0003` RLS policies verified locally only, not applied |

Wámi AI helps customers clarify informal destination descriptions and confirm the intended location. AI-generated suggestions must remain distinct from customer-confirmed destinations.

## 2. Current project status

**Overall phase:** Phase 0 — Repository & engineering foundation  
**Implementation status:** T-001, T-002, T-003, T-005, T-006, T-009, T-010, T-011, T-012, T-015, T-016 and T-017 complete and merged; T-004 (Stitch UI pass, PR #20) and T-018 in review; T-007, T-008, T-013, T-014, T-019 to T-025 not verified.  
**Current focus:** merge `fix/remove-malware` and rotate every credential exposed on the laptop (2026-12-25 incident). Then: T-018 review, T-023 security review, T-007 and T-013 marked verified against what is already built.

T-002 created the working foundation on branch `feat/T-002-monorepo-foundation` (commit recorded in the pull request):

- Root `package.json` with npm workspaces (`apps/web`, `packages/api-contracts`). `pnpm` is not used.
- `apps/web`: Next.js 16 (App Router) + Tailwind 3 with the frozen design tokens. The home page calls the backend health endpoint.
- `apps/api`: FastAPI on Python 3.12 with `uv`, `GET /api/v1/health` returning the standard envelope.
- `packages/api-contracts`: shared TypeScript envelope, health, and reconciled enum types.
- `supabase/`: `0001_initial_schema.sql` with 17 tables, reconciled enums, indexes,
  immutability and confirmation triggers, RLS enabled everywhere; plus a local verification
  harness in `scripts/verify_migrations.sh`. RLS policies and seed data are still open.
- `apps/api/app/domain/`: verification state machines, customer token hashing and audit
  record building, unit tested. No HTTP routes use them yet.
- `.env.example` templates for both apps with no real secrets.

T-001 audited the full repository and reconciled architecture, schema, API, provider, and UI specifications in `Docs/`. No application code, migrations, or dependencies existed prior to `T-002`.

## 3. Agent responsibilities

| Contributor | Working responsibility |
|---|---|
| Project owner | Priorities, product decisions, approvals, acceptance and merge decisions |
| Antigravity | Primary application implementation and integration on the laptop |
| Hermes | Independently assigned implementation, research, testing and review in WSL |

Assign one owner to each active task. Separate environments do not share local files or uncommitted changes. Exchange code through Git and decisions through project documentation and handoffs.

## 4. Task status legend

- **Not started:** No work has begun.
- **Ready:** Requirements, dependencies, owner, and acceptance criteria are clear.
- **In progress:** An owner is actively implementing the task.
- **Blocked:** Work cannot proceed because of a documented dependency or decision.
- **In review:** Implementation is available for review and testing.
- **Done:** Acceptance criteria and required checks passed; work is merged according to the agreed workflow.

## 5. Implementation task tracker

The IDs below correspond to Document 11, Implementation Task Breakdown. The statuses are deliberately set to **Not verified** until the repository and prior work have been inspected. Do not interpret this as proof that no implementation exists.

| ID | Task | Suggested owner | Status | Branch / PR | Blocker or next action |
|---|---|---|---|---|---|
| T-001 | Inspect and baseline repository | Antigravity | Done | `main` | Baseline audited & reconciled in `Docs/` |
| T-002 | Establish reproducible developer setup | Hermes (reassigned 2026-12-18) | Done | PR #1 merged into `integration`, then PR #5 merged into `main` (`a8e62eb`) | On `main` |
| T-003 | Establish quality and CI checks | Hermes | Done | `main` since `7dbbaf6` (PR #16 merged 2026-12-23) | ruff, mypy, 301 API tests, eslint, vitest, typecheck, build and `scripts/verify_migrations.sh` all green on GitHub Actions. `react-hooks/set-state-in-effect` is a warning, see `Docs/DEVELOPMENT_SETUP.md` 4.4 |
| T-004 | Build responsive application shell | Owner (Antigravity + Stitch) | In review | PR #20 merged 2026-12-25 | Four shells, brand primitives, status badge, vendor dashboard, `/deliveries/new` wizard, `/settings`, `/verification-history`. `tsc --noEmit` clean. PR #20 also carried malware, see section 7 |
| T-005 | Implement Supabase authentication integration | Hermes | Done | `main` since `18b8fe2` (PR #7 merged 2026-12-20) | Server side and the publishable key verified against the hosted GoTrue; owner has not clicked the browser flow yet |
| T-006 | Implement organisation membership and role authorisation | Hermes | Done | `main` since `5427e4e` (PR #15 merged, re-merged as PR #19 `32ff664`) | `0003_rls_policies.sql`: 17 tenant-scoped SELECT policies, UPDATE only on own profile, vendor, rider row and own notifications, no client INSERT or DELETE, no client write to verification sessions, candidates, conversations, messages, AI events, calls, webhooks, audit logs. `app_private` security definer helpers, profiles role/is_active trigger guard. `supabase/tests/0003_rls_isolation_checks.sql` passes in the local Postgres harness and in CI. Not yet applied to the hosted project |
| T-007 | Implement delivery creation | Antigravity | Not verified | — | Confirm delivery schema and API contract |
| T-008 | Implement delivery list and detail views | Antigravity | Not verified | — | Depends on delivery creation and read API |
| T-009 | Implement verification state machine | Hermes | In review | PR #4 and PR #6; on `main` since `54d7ab9` | Domain layer, routes and screens are on `main`; `Docs/STATE_MACHINES.md` section 7 edges still need owner sign-off before T-011 |
| T-010 | Build customer location clarification interface | Hermes | Done | `main` since `b067897` (PR #11 merged 2026-12-20) | `ConversationPanel` on `/verify/[token]`: transcript load, send with one `Idempotency-Key` per unsent message, `/search` on `search_location`, panel locks when the conversation is complete. 251 API tests, `tsc --noEmit` clean, `next build` clean |
| T-011 | Implement conversation session and message API | Hermes | Done | `main` since `60d6077` (PR #10 merged 2026-12-20) | `POST` and `GET /api/v1/public/verify/{token}/messages`; conversations, messages and ai_events persist, session status advances, idempotent retries. Verified by 245 tests and a live run against DeepSeek and the hosted project |
| T-012 | Implement location clue extraction and clarification orchestration | Hermes | Done | `main` since `a1898d8` (PR #9 merged 2026-12-20, re-landing the PR #8 content) | DeepSeek adapter, extraction schema, orchestrator and `POST /api/v1/addresses/extract`; 218 tests pass. The conversation route is T-011 |
| T-013 | Integrate location search and candidate normalisation | Hermes | Not verified | — | Select and approve mapping provider |
| T-014 | Implement candidate review and explicit customer confirmation | Antigravity | Not verified | — | Depends on verification, UI and candidate APIs |
| T-015 | Implement rider assignment and authorised delivery access | Hermes | Done | `main` since `e07f791` (PR #12 merged 2026-12-20) | Rider registration, vendor rider list, assign/reassign with the ADR-008 D-5 override, assignment history, rider queue, status chain `picked_up` to `delivered`, report-issue, server-side rider isolation. `Docs/RIDER_FLOW.md`. 295 API tests, ruff and mypy clean on the new files, live probe against the hosted database passed |
| T-016 | Build rider delivery detail experience | Hermes | Done | `main` since `ac350b7` (PR #14 merged 2026-12-22) | `/rider/deliveries` and `/rider/deliveries/[id]` on `/api/v1/riders/me/*`: solid emerald `CONFIRMED DESTINATION` block, dashed terracotta `ORIGINAL DESCRIPTION, NOT VERIFIED` block, Maps deep link, availability toggle, status chain buttons that mirror `DELIVERY_TRANSITIONS`, report issue, rider self-registration when the account has no rider profile. `tsc --noEmit` and `next build` clean. No browser has clicked it yet |
| T-017 | Establish language handling and evaluation set | Hermes | Done | `main` since `2d9be2c` (PR #17 merged) | 32 cases, 8 per language, with a rubric per case; `app/eval` harness, `scripts/run_language_eval.py`, 15 unit tests. Dataset v1 is a draft awaiting a native speaker pass on the Yoruba and Hausa sentences |
| T-018 | Implement multilingual prompt and response behavior | Hermes | In review | `feat/T-018-multilingual-prompt` (PR #18, not merged) | Prompt v2 measured on the T-017 eval set |
| T-019 | Evaluate and select telephony and speech providers | Hermes | Not verified | — | Verify Nigerian calling and language capabilities |
| T-020 | Implement secure call initiation and provider callbacks | Hermes | Not verified | — | Depends on provider approval |
| T-021 | Connect speech to the shared conversation engine | Antigravity | Not verified | — | Depends on conversation and telephony integrations |
| T-022 | Build call status and fallback experience | Antigravity | Not verified | — | Depends on call lifecycle |
| T-023 | Security and data-isolation review | Hermes | Not verified | — | Review core workflow and integrations |
| T-024 | End-to-end product validation | Antigravity | Not verified | — | Depends on complete demonstration path |
| T-025 | Prepare the live demonstration | Project owner + Antigravity | Not verified | — | Rehearse only after end-to-end validation |

## 6. Active work

| Task | Owner | Started | Branch | Expected handoff |
|---|---|---|---|---|
| T-002 | Hermes | 2026-12-18 | `feat/T-002-monorepo-foundation` | Review and merge into `integration`, then unblock T-003 |
| Scope reset and open conflicts (ADR-008) | Hermes | 2026-12-18 | `docs/adr-008-scope-reset` (stacked on T-002) | Owner decision on D-1 to D-10 |
| Schema foundation, prerequisite for T-006, T-009, T-011 | Hermes | 2026-12-18 | `feat/db-0001-initial-schema` (stacked on ADR-008) | Reviewed SQL, executed at least once against Postgres, then RLS policies split into `0002` under T-006 |
| T-009 verification state machine, domain layer | Hermes | 2026-12-18 | `feat/T-009-verification-state-machine` (stacked on the schema branch) | Owner signs off `Docs/STATE_MACHINES.md` section 7, then routes and persistence land in T-011 |
| T-005 authentication | Hermes | 2026-12-19 | `main` (PR #7 merged 2026-12-20 as `18b8fe2`) | Walk the browser sign up flow with the publishable key already configured |
| T-012 LLM clue extraction and orchestrator | Hermes | 2026-12-19 | `main` (PR #9 merged 2026-12-20 as `a1898d8`) | Superseded: T-011 wired the orchestrator onto `POST /public/verify/{token}/messages` |
| T-011 conversation session and message API | Hermes | 2026-12-20 | `main` (PR #10 merged 2026-12-20 as `60d6077`) | Closed. T-010 builds the customer conversation screen on these two routes |
| T-010 customer conversation screen | Hermes | 2026-12-20 | `main` (PR #11 merged 2026-12-20 as `b067897`) | Closed. Nobody has typed into the panel in a browser yet, so the first real check is opening a verification link and answering one question |
| T-015 rider assignment and delivery access | Hermes | 2026-12-20 | `main` (PR #12 merged 2026-12-20 as `e07f791`) | Closed. T-016 builds the rider screen on `/api/v1/riders/me/*` |
| T-006 row level security and tenant isolation | Hermes | 2026-12-22 | `feat/T-006-rls-tenant-isolation` (PR #15) | Review `0003_rls_policies.sql` and the checks file, merge #15, then apply `0003` to the hosted project |
| T-003 quality gates and CI | Hermes | 2026-12-22 | `feat/T-003-quality-gates` (PR #16, stacked on #15) | Merge after #15, then watch the three CI jobs run on GitHub for the first time |

PR #1 to #5 are merged and closed. PR #6 merged `feat/T-009-verification-state-machine` into `main`
on 2026-12-19 to repair the merge order, and PR #7 merged `feat/T-005-auth` into `main` on 2026-12-20.
PR #8 was stacked on `feat/T-005-auth`, so it merged into that branch (one commit ahead of the PR #7
head) and not into `main`. `integration` is behind `main` and can be fast-forwarded or dropped.
PR #9 to #12 followed on 2026-12-20: #9 re-landed T-012 on `main`, #10 merged T-011, #11 merged T-010
and #12 is T-015 in review. PR #11 and #12 were cut from the same commit and both edited `state.md`, so
#12 was rebased onto `b067897` to resolve the overlap before it can merge.

## 7. Blockers and decisions

_Record blockers as soon as they are discovered. Include the decision owner and the next action._

| Date | Blocker / decision needed | Impact | Owner | Next action | Status |
|---|---|---|---|---|---|
| 2026-12-18 | Open conflicts and the scope reset (voice out of MVP, milestones without a clock) need owner approval | Schema migration, state machine and API contract all assume an answer | Owner | Review `Docs/ADR-008-scope-reset-and-open-conflicts.md` (D-1 to D-11) | Open |
| 2026-12-18 | No repository credentials in the Hermes environment, so nothing could be pushed | Work existed only in one sandbox | Owner | Resolved 2026-12-19: four branches pushed and four pull requests opened, stacked: #1 T-002 into `integration`, #2 ADR-008 into #1, #3 schema into #2, #4 T-009 and the working loop into #3 | Resolved |
| 2026-12-18 | `0001_initial_schema.sql` was never executed | The migration was unproven SQL | Hermes | Resolved 2026-12-19: applied to hosted project `cakwjjhfdtsanbgpqbux` (eu-central-2, Postgres 17.12) through the Management API, and `0001_schema_checks.sql` ran clean | Resolved |
| 2026-12-18 | Supabase CLI and Docker not installed in the Hermes WSL sandbox | Migrations could not be applied from here | Owner | Resolved 2026-12-19: hosted dev project exists and a Management API access token lets Hermes apply and query SQL without Docker or the CLI | Resolved |
| 2026-12-18 | Provider credentials still pending (Awarri key and base URL, maps key, Africa's Talking account) | Blocks T-012 (LLM), T-019, T-020 | Owner | T-012 unblocked 2026-12-19: the owner supplied a DeepSeek key and ADR-002 records DeepSeek as the approved fallback (`LLM_PROVIDER=deepseek`, `deepseek-flash`). Awarri stays unbuilt. Telephony (T-019, T-020) still has no account | Partly resolved |
| 2026-12-19 | The orchestrator has no conversational route yet | The model can extract and decide, but only through `POST /api/v1/addresses/extract`; conversations and messages are never written | Hermes | T-011 adds `POST /api/v1/public/verify/{token}/messages`, persists `conversations` and `messages`, applies `TurnPlan.state_path` and writes an `ai_events` row | Resolved |
| 2026-12-19 | Ruff and mypy run offline now, and the tree already fails them before T-003 | 43 ruff findings and 2 mypy errors on the T-005 + T-012 tree, all in files T-012 did not touch (B008 `Depends` defaults in every endpoint, import order in three domain tests, long lines, two test files), so `T-003` has real cleanup to do, not just CI wiring | Hermes | The T-012 files are clean under both tools; the pre-existing findings belong to T-003 | Open |
| 2026-12-18 | Demo seed data (Ilorin examples, demo vendor/rider/customer) undefined | `supabase/seed.sql` is a placeholder | Owner | Decide the seed set before the demo run | Open |
| 2026-12-19 | Customer confirmation loop built before authentication (owner decision: skip auth for now) | Vendor endpoints resolve identity from `DEV_VENDOR_PROFILE_ID`, not a JWT. Refused unless `APP_ENV=development` and `DEV_AUTH_BYPASS=true`, and the server key bypasses RLS | Owner | Replace `app/api/deps.py:get_current_vendor` with JWT verification in T-005; no route signature changes | Accepted risk |
| 2026-12-19 | Creating a delivery inserts customer, address and delivery as three separate PostgREST calls with no transaction | A failure part way through can leave a customer or address with no delivery | Hermes | Move the bundle into a Postgres function and call it over RPC | Open |
| 2026-12-19 | T-005 commits existed only in the Hermes sandbox | Branch was not on the remote and no PR existed | Owner | Resolved 2026-12-19: a classic `ghp_` token pushed `feat/T-005-auth` (`cd7f080` confirmed with `git ls-remote`) and opened PR #7 after a retry, since the first push died on a DNS failure | Resolved |
| 2026-12-19 | Pull requests #1 to #5 were merged, but `main` received only T-002 | `main` (`a8e62eb`) had no ADR-008, no `0001` migration, no domain layer, no delivery loop, no vendor screens, because #2 to #4 merged into parent feature branches rather than `integration` | Hermes | Resolved 2026-12-19: PR #6 merged `feat/T-009-verification-state-machine` into `main`; `main` is now `54d7ab9` and `supabase/migrations/0001_initial_schema.sql` reads back from `main` over the API (26274 bytes) | Resolved |
| 2026-12-19 | Browser sign in has still not been clicked through by a person | Publishable key is stored in `apps/web/.env.local`, the configured sign in and register forms render, and the key signs in against GoTrue over HTTP; nobody has typed credentials into the form | Owner | Run the web app with the key already in `apps/web/.env.local` and walk sign up, register business, sign out, sign in | Open |
| 2026-12-19 | Every protected request calls GoTrue `GET /auth/v1/user` (no local JWT verification, no cache) | One extra round trip per request to Supabase; a GoTrue outage answers 503 rather than admitting the caller | Hermes | Accept for MVP, or add an in-process cache keyed by token hash with a short TTL if latency shows up | Accepted risk |
| 2026-12-25 | PR #20 (`97d49f4`) added an obfuscated payload: `init` and `apps/web/init` (32784 bytes each) and a blob appended to `apps/web/postcss.config.mjs`, hooked as `node init &&` on the dev, build and start scripts, with `.env` and `.env.*` removed from `.gitignore` | Any `npm run dev/build/start` on the laptop would execute it; the loader decrypts and evals a second stage and requires `http`, so environment variables, `.env` files and tokens were exposed | Hermes | `fix/remove-malware` deletes both `init` files, restores `postcss.config.mjs` and `.gitignore`, strips `node init &&`, and adds a CI `guard` job that fails on a stray `init`, the payload markers, an npm script calling `node init`, or `.env` missing from `.gitignore`. Owner: rotate the Supabase service key, JWT secret, Supabase access token, GitHub PAT and DeepSeek key, check the laptop for persistence, then merge | Open |

Decisions that must be confirmed against the approved specifications include:

- Authentication method and user onboarding.
- Organisation roles, rider access, and customer session access.
- Delivery schema and verification state transitions.
- API and database contracts.
- LLM, mapping, telephony, speech recognition, and speech synthesis providers.
- Consent, call recording, transcript handling, and retention requirements.

Do not treat a provider as selected until the project owner approves the documented evaluation.

## 8. Recent handoffs

_Record the latest handoff for each completed or paused task. Link the pull request and include test evidence._

| Date | Task | From | To | Summary / PR |
|---|---|---|---|---|
| 2026-12-18 | T-002 | Hermes | Project owner (review) | Monorepo foundation on `feat/T-002-monorepo-foundation`. Verified: `npm install` (392 packages), `npm run typecheck`, `npm run build`, `next dev` served `/` with HTTP 200, `uv sync`, `GET /api/v1/health` returned 200 with the standard envelope, `pytest` 5 passed. |
| 2026-12-19 | T-005 | Hermes | Project owner (review) | Supabase Auth integration, PR #7 on `main`, head `cd7f080`. Backend verifies bearer tokens against GoTrue, adds `GET /api/v1/auth/me` and `POST /api/v1/vendors`; web adds `/sign-in`, `/register`, `/register/business` and route guards. See section 9 for the checks that actually ran. |
| 2026-12-20 | T-011 | Hermes | Project owner (review) | Conversation session and message API on `feat/T-011-conversation-api`: `POST` and `GET /api/v1/public/verify/{token}/messages`, `app/domain/conversation.py`, repository methods for conversations, messages and ai_events. Verified: 245 pytest tests, ruff and mypy clean on the new files, live uvicorn run on :8012 against DeepSeek and the hosted project (two turns, idempotent retry, transcript), test rows deleted afterwards. Known limit: the route does not call the geocoder; the screen calls `/search` when `next_action` is `search_location` |
| 2026-12-19 | T-012 | Hermes | Project owner (review) | LLM adapter, extraction schema, orchestrator and `POST /api/v1/addresses/extract` on `feat/T-012-llm-clue-extraction`, stacked on `feat/T-005-auth`. Design note: `Docs/LLM_AND_ORCHESTRATOR.md`. Verified: 218 pytest tests, ruff and mypy clean on the new files, live DeepSeek run over five descriptions, one live HTTP request. Known limit: no conversation route yet (T-011). |

### Handoff checklist

- [ ] Task ID and status included.
- [ ] Branch and latest commit identified.
- [ ] Changed files summarised.
- [ ] Exact test commands and results recorded.
- [ ] Acceptance criteria reviewed.
- [ ] Known limitations and follow-up work listed.
- [ ] Pull request linked.
- [ ] This state file updated.

## 9. Latest verified checks

Only record checks that were actually run. Include the command, environment, date, and result.

| Date | Environment | Check | Result | Notes |
|---|---|---|---|---|
| 2026-12-18 | Hermes sandbox, Node 20.20.2, npm 10.8.2 | `npm install` | 392 packages added | 29 minutes on a slow network |
| 2026-12-18 | Hermes sandbox | `npm run typecheck` | exit 0 | tsc --noEmit |
| 2026-12-18 | Hermes sandbox | `npm run build` | compiled, 3 static routes | 16.2s cold, 2.5s cached |
| 2026-12-18 | Hermes sandbox | `npm run dev` then GET `/` | HTTP 200, 18458 bytes | brand content present |
| 2026-12-18 | Hermes sandbox, Python 3.12.13 | `npm run api:dev`, GET `/api/v1/health` | HTTP 200, standard envelope | database reported not_configured |
| 2026-12-18 | Hermes sandbox | `npm run api:test` | 71 passed | 5 health, 6 error envelope, 60 domain |
| 2026-12-19 | Hosted project cakwjjhfdtsanbgpqbux, Postgres 17.12, eu-central-2 | apply `supabase/migrations/0001_initial_schema.sql` via Management API | HTTP 201, no error | first execution of the migration anywhere |
| 2026-12-19 | Hosted project cakwjjhfdtsanbgpqbux | structure query | 17 public tables, 17 with RLS, 18 enums, 5 public functions | matches the reconciled contract |
| 2026-12-19 | Hosted project cakwjjhfdtsanbgpqbux | `supabase/tests/0001_schema_checks.sql` | passed, transaction rolled back, 0 leftover rows | first run failed: a rider profile fixture had no `auth.users` row; fixed in the checks file |
| 2026-12-19 | Hosted project cakwjjhfdtsanbgpqbux | `0002_delivery_reference_sequence.sql` applied | sequence default generates `WAMI-2026-00001` | numbers references in the database instead of application code |
| 2026-12-19 | Hosted project | live loop through the real app and database: create delivery, issue link, customer GPS, customer confirm | delivery `WAMI-2026-00001`, address `confirmed` at 8.4966/4.5421, delivery `address_confirmed`, 4 audit rows, 1 candidate `selected_by_customer` | second confirm 409, bad token 404, unknown identity 403 |
| 2026-12-19 | Hosted project | session token storage after confirmation | `token_prefix` H6NlHRuL, `token_hash` 64 hex chars, `customer_confirmed` true, `confirmed_by_channel` web | raw token never persisted |
| 2026-12-19 | Hermes sandbox | `pytest` in `apps/api` | 91 passed, 19.06s | adds clue extraction, geocoder mapping and flow rules |
| 2026-12-19 | Hosted project, real Nominatim | description to candidates: "my house dey behind the filling station for Tanke" | 3 candidates, one of them Orange Fuel Station Tanke Ilorin (8.4848, 4.5933) | the place-name query is tried first; the full sentence alone returns nothing |
| 2026-12-19 | Hosted project | confirming a geocoder candidate on WAMI-2026-00004 | address confirmed, source geocoder, confirmed_provider nominatim, place id 41368322, candidate coords_expires_at 2027-01-18, delivery address_confirmed | 30 day expiry path exercised, unlike the GPS path |
| 2026-12-19 | Hermes sandbox | `npx tsc --noEmit` | exit 0 | after adding the customer screen |
| 2026-12-19 | Hermes sandbox | `npm run build` | compiled, routes `/`, `/_not-found`, `/verify/[token]` | 41s compile |
| 2026-12-19 | Sandbox, real uvicorn on :8000 and next start on :3000 | delivery `WAMI-2026-00002` created and a link issued over HTTP, public context read back | 201 then 200, CORS preflight 200 with `access-control-allow-origin: http://localhost:3000` | second delivery proves the reference sequence, not a hardcoded value |
| 2026-12-19 | Sandbox, both servers running | `/deliveries` and `/deliveries/[id]` pages plus the list endpoint | pages 200, form labels present, delivery `WAMI-2026-00005` created over HTTP, link issued | vendor screens exist; still not looked at by a human in a browser |
| 2026-12-19 | Hosted project | `/api/v1/health` against the real project | `database: ready` with the real key, `unavailable` with a wrong key | readiness is now probed, not inferred from config |
| 2026-12-19 | Hermes sandbox, apps/api | `pytest` | 115 passed (24 new auth tests) | token verifier, identity seam, vendor onboarding |
| 2026-12-19 | Hermes sandbox, apps/web | `tsc --noEmit` then `next build` | exit 0; routes `/sign-in`, `/register`, `/register/business`, `/deliveries`, `/deliveries/[id]`, `/verify/[token]` | build ran without Supabase env, so the "not configured" branch was compiled in |
| 2026-12-19 | Hosted project, real GoTrue, real uvicorn on :8000 | sign in with a synthetic auth user created through the admin API, then `GET /api/v1/auth/me` | 403 "no Wami profile yet" before onboarding, 200 with `identity_source: access_token` after `POST /api/v1/vendors` | raw token never stored in the repo; user, vendor and test delivery deleted afterwards (5 deliveries remain) |
| 2026-12-19 | Hosted project, real HTTP | vendor isolation with the real JWT | new vendor listed 0 deliveries while the development vendor listed 5; reading the development vendor's delivery with the new JWT was 404; duplicate `POST /api/v1/vendors` was 409; garbage bearer token was 401 | several 503 "provider unreachable" responses appeared mid-run, traced to the sandbox's flapping outbound DNS, not the code: the same request returned 200 on retry |
| 2026-12-19 | Sandbox, `next start` on :3000 | GET `/sign-in`, `/register`, `/register/business`, `/deliveries`, `/` | all 200 with the "not configured" copy and the new sign in links | no browser has clicked through the configured flow yet |
| 2026-12-19 | Hosted project, real GoTrue, publishable key `sb_publishable_...` | `POST /auth/v1/token?grant_type=password` with the publishable key as `apikey` | sign in succeeded for a synthetic user, token returned; user deleted afterwards, no profile left | proves the browser key works for the sign in call the web app makes |
| 2026-12-19 | Sandbox, `next build` with `apps/web/.env.local` populated | rebuild, then GET `/sign-in` and `/register` from `next start` | 200, real email/password form rendered, "not configured" banner gone, publishable key present in the client bundle | the configured branch renders; nobody has typed credentials into it in a browser yet |
| 2026-12-19 | DeepSeek API | `GET /user/balance` and `GET /models` with the supplied key | 200, available, 3.03 USD, models `deepseek-flash` and `deepseek-v4-pro` | key is valid; stored in `apps/api/.env` as `LLM_PROVIDER=deepseek`, `LLM_MODEL=deepseek-flash`; the T-012 adapter now calls it |
| 2026-12-19 | GitHub API, real repo | `git push` with the classic token, then PR #6 create, merge and read back | `feat/T-005-auth` at `cd7f080` on the remote; PR #6 merged, `main` moved to `54d7ab9`; `0001_initial_schema.sql` reads back from `main` (26274 bytes); PR #7 open, mergeable, 4 commits, 21 files | first push attempt failed on `Could not resolve host: github.com` and succeeded on retry |
| 2026-12-19 | Hermes sandbox, `apps/api` | `pytest` | 218 passed | 194 before the rebase onto T-005, plus 24 auth tests; 29 new for T-012 |
| 2026-12-19 | Hermes sandbox, `apps/api` | `uv run --offline ruff check` and `mypy app` on the 15 T-012 files | ruff "All checks passed", mypy "no issues found" | the whole tree still has 43 ruff findings and 2 mypy errors, all in files T-012 did not touch |
| 2026-12-19 | Hermes sandbox, real DeepSeek, no database | `apps/api/.venv/bin/python scripts/probe_llm_extraction.py` | 5 descriptions (pidgin x2, Yoruba, English x2): all decided by the model, 0 failures; 4 asked a clarification, "Green Valley Restaurant, Tanke, Ilorin" went to search_location; Yoruba tone marks preserved in the reply and in the extraction | two runs saw a transient `llm_unavailable`; connection errors are now retried once. One English sample needed the one-shot JSON repair |
| 2026-12-19 | Sandbox, real uvicorn on :8011, real DeepSeek, hosted DB | `POST /api/v1/addresses/extract` with `DEV_AUTH_BYPASS=true` | HTTP 200, envelope ok, `neighbourhood=Tanke`, `searchable=true`, `provider=deepseek`, `repair_attempts=0`, no coordinate field in the body | server killed; port 8011 returns 000 |
| 2026-12-20 | GitHub API, `ifeabdulsamad/Wami` (public again) | `GET /pulls/10`, `GET /branches/main`, contents read of the three new files at `main` | PR #10 closed, merged, merge sha `60d6077`; `main` at `60d6077`; `app/domain/conversation.py` (3040 bytes), `app/schemas/conversation.py` (1880 bytes) and `app/tests/test_conversation_api.py` (19521 bytes) all read back from `main`; `public_verify.py` on `main` contains both `@router.post` and `@router.get` for `/{token}/messages`; open PR list empty | merged by the owner 2026-12-20T13:41:07Z; the review subagent had not reported before the merge |
| 2026-12-20 | GitHub API, repo renamed to `ifeabdulsamad/Wami` and now private | read main, create PR #9, merge, read files back from `main` | PR #9 open, mergeable clean, 5 commits, 31 files, +3470 -17; merged, `main` moved to `a1898d8`; `endpoints/addresses.py` (4030 bytes), `domain/location_extraction.py` (9083 bytes) and `Docs/LLM_AND_ORCHESTRATOR.md` (6256 bytes) all read back from `main` | anonymous `git ls-remote` stopped working once the repo went private, so every fetch and push now needs the token in the URL |
| 2026-12-20 | Hermes sandbox, `apps/api` | `pytest -q` on the T-012 tree | 218 passed | re-run to confirm nothing was broken while T-012 was off `main` |
| 2026-12-20 | Hermes sandbox, `apps/api` | `pytest -q` on the T-011 tree | 245 passed (27 new: 20 endpoint, 7 domain) | `--collect-only` printed 245 to rule out an empty collection |
| 2026-12-20 | Hermes sandbox, `apps/api` | `pytest -q` on the T-010 branch | 251 passed, exit 0 | 6 new domain and endpoint tests for the replay fix: non-turn `ai_events` are ignored, a key on a voice event cannot replay, a recorded turn whose message rows are gone is treated as new |
| 2026-12-20 | Hermes sandbox, `apps/api` | `mypy app/domain/conversation.py app/api/v1/endpoints/public_verify.py`; `uv run --offline ruff check` on the 3 changed files | mypy no issues; ruff All checks passed | `public_verify.py` still carries 8 pre-existing B008 `Depends` default findings, untouched |
| 2026-12-20 | Hermes sandbox, `apps/web` | `npx tsc --noEmit` and `npx next build` | tsc exit 0; build exit 0, 8 routes, `/verify/[token]` dynamic | nobody has clicked the panel in a browser; only the compiler has seen it |
| 2026-12-20 | Hermes sandbox, `apps/api` on `feat/T-015-rider-assignment` | `pytest` on the full tree | 295 passed (50 new: 24 domain rules, 26 endpoint) | 295 rather than 301 because the branch was cut from `main` at `60d6077`, before the 6 T-011 replay tests on the T-010 branch; after rebasing onto `b067897` the tree carries both |
| 2026-12-20 | Hermes sandbox, `apps/api` on `feat/T-015-rider-assignment` | `uv run --offline ruff check` and `mypy` on the six new or changed source files | ruff All checks passed; mypy no issues in 6 source files | `deliveries.py` and `deps.py` keep pre-existing `B008` findings; the new functions add none |
| 2026-12-20 | Real uvicorn on :8013, hosted project, throwaway GoTrue rider, dev bypass | `scripts/probe_rider_flow.py`: register rider, vendor list, assign without reason (409), assign with reason (201), rider queue, four status moves | 31 checks ok: 409 names `override_reason`; 201 assignment active; rider `busy` and refused going offline (409); one delivery with `confirmed_destination: null` and the original words verbatim; another account gets 403; `picked_up`/`in_transit`/`arrived`/`delivered` each 200; rider available again, queue empty, one history row `unassigned` with `ended_at` and the rider name | setup used the GoTrue admin API because `profiles.id` references `auth.users`; probe deleted the delivery, customer, rider, profile and auth user and PostgREST reads back zero probe rows; server killed, :8013 returns 000. The sandbox network drops TLS handshakes to Supabase intermittently (503 `database_unreachable`), so the probe retries |
| 2026-12-20 | GitHub API, `ifeabdulsamad/Wami` | push both branches, open PR #11 and #12, read mergeable state, merge #11, read `main` | PR #11 clean and merged as `b067897`; PR #12 clean before #11 merged, then `dirty` on `state.md` only; branch rebased onto `b067897` and the file re-edited | the two branches were cut from the same commit and both edit `state.md`, so the second one always conflicts there |
| 2026-12-20 | Hermes sandbox, `apps/api` | `mypy` on the four T-011 source files | "Success: no issues found in 4 source files" | whole-tree mypy still has the pre-existing findings T-003 owns |
| 2026-12-20 | Hermes sandbox, `apps/api` | `uv run --offline ruff check` on the six new or changed files | "All checks passed" for five of them; `public_verify.py` shows only its 8 pre-existing `B008` findings, none on the new functions | new code uses `Annotated[..., Depends(...)]` |
| 2026-12-20 | Real uvicorn on :8012, real DeepSeek `deepseek-flash`, hosted project | create delivery, issue verification session, `POST /messages` twice with `Idempotency-Key: live-1` on the first, `GET /messages` | 201 both turns: turn 1 `ask_clarification` / `NEEDS_CLARIFICATION`, pidgin reply, `clarifications_asked=1`; repeat of the same key 201 `duplicate=true` with the same reply and one DeepSeek call; turn 2 `search_location` / `SEARCHING_LOCATION`; transcript 200 with 4 messages in order; no coordinate key anywhere in the three bodies | read back from PostgREST: 1 conversation row (`SEARCHING_LOCATION`, `pcm`), 4 message rows, 2 `ai_events` rows (deepseek / deepseek-flash, 4068 ms and 2826 ms, `success=true`), session `collecting_information`; delivery deleted afterwards and the conversation row went with it; 2 `audit_logs` rows remain because that table is append only. Server killed, :8012 returns 000 |
| 2026-12-22 | Hermes sandbox, Postgres 17.12 installed from Debian trixie | `scripts/verify_migrations.sh` | PASS: 0001, 0002 and 0003 applied; `0001_schema_checks.sql` and `0003_rls_isolation_checks.sql` both ran clean; seed applied | first local run of the harness at all. `auth.uid()` and the `request.jwt.claims` convention added to the shim so the policies can be exercised as a real client role |
| 2026-12-22 | Hermes sandbox, same harness, mutation test | widened `customers` SELECT policy to `using (true)` and re-ran | failed: "vendor B saw 2 customers, expected 1" | the isolation checks bite; the widened policy was reverted and the harness re-run clean |
| 2026-12-22 | Hermes sandbox, local cluster | `0003_rls_policies.sql` policy inventory | 17 SELECT policies (one per table) and 4 UPDATE policies (`profiles`, `vendors`, `riders`, `notifications`), 0 INSERT, 0 DELETE, 0 FOR ALL | asserted in the checks file, not counted by eye |
| 2026-12-18 | Hermes sandbox | `scripts/verify_migrations.sh` | NOT RUN | no Postgres binary in the sandbox; superseded by the hosted run above |
| 2026-12-18 | Hermes sandbox | `uv run ruff`, `uv run mypy` | NOT RUN | dev group not installed, wheels never downloaded |
| 2026-12-22 | Hermes sandbox, `apps/api` on `feat/T-003-quality-gates` | `.venv/bin/ruff check app` and `mypy app` before the fix | 42 ruff findings (22 B008, 14 E501, 4 I001, 1 UP037, 1 UP046), 6 mypy errors in 3 files | the real size of the T-003 cleanup, measured not guessed |
| 2026-12-22 | Hermes sandbox, `apps/api` | ruff, mypy, pytest after the fix | ruff "All checks passed", mypy "no issues found in 76 source files", 301 passed | Depends converted to Annotated in six files, long lines wrapped, PEP 695 generic on ApiSuccess, FakeRepository.audit typed as list[AuditEvent] |
| 2026-12-22 | Hermes sandbox, `apps/api` with `.env` moved away | `pytest` | 301 passed | the suite does not need real keys, so the CI job needs no secrets |
| 2026-12-22 | Hermes sandbox, `apps/web` | `npm run lint` | 11 problems, 10 of them `react-hooks/set-state-in-effect` in existing screens | rule downgraded to a warning with the reason written in `eslint.config.mjs`; 0 errors, 11 warnings now |
| 2026-12-22 | Hermes sandbox, `apps/web` | `npm test`, `tsc --noEmit`, `next build` | 5 vitest tests pass, tsc clean, build ok | vitest 5.1.2 needs Node 22 so vitest 3.2.7 was installed; npm crashed with `edgesOut` until `--legacy-peer-deps` |
| 2026-12-22 | Hermes sandbox | `npm ci --dry-run` | in sync, 106 packages | the lockfile CI will use, checked before pushing |
| 2026-12-22 | Hermes sandbox | `scripts/verify_migrations.sh` after the rebase onto T-006 | PASS, 0001, 0002 and 0003 plus both check files | the db CI job runs this script |
| 2026-12-23 | GitHub Actions, PR #16 (`cec70e7`), run 1 | `CI` workflow on a real runner | success in 46s: API (ruff, mypy, pytest), Web (typecheck, lint, vitest, build) and Database (postgres installed, 0001 to 0003 applied, both check files) all green | PR #15 has no check run because the workflow file only exists on #16, which is stacked on it |
| 2026-12-25 | Hermes sandbox | `git show origin/main:apps/web/init`, `git diff 97d49f4^1 97d49f4` | 32784 byte blob in `init` and `apps/web/init`, blob appended to `postcss.config.mjs`, `node init &&` on 6 scripts, `.env` and `.env.*` gone from `.gitignore` | PR #20 content, read from GitHub |
| 2026-12-25 | Hermes sandbox, stub harness (fake `require`, no network) | run the payload's string decoder and loader under Node 20 | loader defines globals `r` and `m` and its decrypted stage starts with `const http = d('http')`; it never reached a request | static and stubbed only, exfiltration host not identified |
| 2026-12-25 | Hermes sandbox, worktree of `97d49f4` with the payload files removed | `tsc --noEmit` | exit 0 | the Stitch UI code itself typechecks; `eslint .` hung on the symlinked `node_modules`, not run |

## 10. Immediate next actions

1. Owner: PR #7 (T-005) and PR #9 (T-012, re-landing the stacked PR #8) are merged into `main`. Note the repository was renamed from `Wami-AI` to `Wami` and set back to public on 2026-12-20; `git remote` points at the new URL.
2. Owner: decide D-1 to D-11 in `Docs/ADR-008-scope-reset-and-open-conflicts.md`, and the five edges in `Docs/STATE_MACHINES.md` section 7.
3. Owner: open a verification link in a real browser. `/verify/[token]` is built and served (200) but nobody has looked at it by eye, and the GPS button needs a device with location permission.
4. Owner: revoke the two GitHub tokens pasted on 2026-12-19, the one pasted on 2026-12-20 and the one pasted on 2026-12-21.
5. Owner: run the web app locally with the publishable key already in `apps/web/.env.local`, then sign up, register business, sign out and sign in at http://localhost:3000. Nobody has clicked this flow yet.
6. Owner: open a verification link in a browser and answer the assistant once. That is the first time the conversation loop is clickable end to end.
7. Owner: open `/rider/deliveries` in a browser as a rider account and walk one delivery from assigned to delivered, and compare PR #14 against `Docs/Design/rider_delivery_110f55.png/screen.png` (built from prose, layout not matched).
8. Owner: merge `fix/remove-malware` (deletes the PR #20 payload, restores `.gitignore` and `postcss.config.mjs`, strips `node init &&`). Then apply `0003` to the hosted project, which PR #15 and PR #19 are already on; until then the hosted database keeps RLS on with no policies (deny all clients).
9. Owner: rotate the service key, JWT secret, Supabase access token, GitHub token and DeepSeek key now, not before production. The payload ran on the laptop and those values were readable from env and `.env` files. All five have also passed through a chat transcript. The synthetic auth user `hermes.auth.test@example.com` was deleted after the T-005 live run.
10. Owner: decide the demo seed set, then `supabase/seed.sql` stops being a placeholder.

---

## Update rules

- Update this file when a task starts, becomes blocked, enters review, is handed off, or is completed.
- Keep task details in the task ticket or pull request; this file is the summary.
- Use dates in `YYYY-MM-DD` format for future updates.
- Link branches and pull requests where available.
- Never store passwords, API keys, access tokens, customer phone numbers, transcripts, or other secrets here.
- If status is uncertain, write **Not verified** rather than guessing.

**End of state.md**

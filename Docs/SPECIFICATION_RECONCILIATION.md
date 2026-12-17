# Wámi AI — Authoritative Specification Reconciliation (Database, API & States)

**Status:** Approved Authoritative Contract (2026-12-17)  
**Date:** 2026-12-17  
**Replaces/Reconciles Conflicts Across:** `PRD.md`, `ARCHITECTURE.md`, `technical-architecture.md`, `API specification and integration.md`, `Database schema.md`, `AI AGENT ARCHITECTURE AND TOOL SPECIFICATIONS.md`, `Docs/Design/UI.md`, and `Docs/Design/responsive-specs.md`.

> Existing root documents have **not** been overwritten. Once approved, this document serves as the single source of truth for schema migrations (`supabase/migrations/`), FastAPI Pydantic schemas (`apps/api`), and shared TypeScript contracts (`packages/api-contracts`).

---

## 1. Document Precedence & Conflict Resolution Summary

| Subject | Conflicting Sources | Authoritative Resolution |
|---|---|---|
| **Monorepo layout** | `frontend/`+`backend/` vs `services/api` vs `apps/api` | `apps/web`, `apps/api`, `packages/api-contracts`, `supabase`, `Docs` (per Owner directive & `technical-architecture.md`) |
| **AI pattern** | 5 agents (`Wami.pdf`) vs 1 orchestrator (`PRD.md`, `WAMI-AI-003`) | **1 central orchestrator** with deterministic Python tools (`WAMI-AI-003`) |
| **Language codes** | `"yoruba"`/`"pidgin"` (`PRD.md` JSON) vs `en`/`yo`/`pcm`/`ha` | Canonical BCP-style codes **`en`**, **`yo`**, **`pcm`**, **`ha`** everywhere |
| **API routes** | `ARCHITECTURE.md` §8.2 vs `WAMI-API-005` vs `Wami.pdf` | Reconciled `/api/v1` table in **Section 5** below |
| **Verification & Delivery statuses** | 4 differing lists across PRD, DB, AI, UI | Reconciled canonical enums in **Section 3** below |
| **Customer link auth** | `Bearer <supabase_jwt>` only (`WAMI-API-005`) vs `/verify/[token]` | Scoped `X-Verification-Token` / path token endpoints (`/api/v1/public/verify/{token}/*`) |
| **Customer tenant isolation** | `customers` missing `vendor_id` (`WAMI-DB-004`) | Add required `customers.vendor_id` FK referencing `vendors(id)` |
| **Rider assignment** | ER diagram has `RIDER ASSIGNMENTS`, SQL tables & API omit it | Add `rider_assignments` table + `POST /deliveries/{delivery_id}/assign-rider` |
| **Order reference** | Required by `PRD.md` & UI (`ORD-8821`), missing in `WAMI-DB-004` | Add `deliveries.order_reference` (`TEXT NULL`) |

---

## 2. User Roles, Ownership & Permission Matrix

### Existing Requirements + Recommended Reconciliation

| Role | Identity Mechanism | Permitted Scope | Forbidden Operations |
|---|---|---|---|
| **`admin`** | Supabase Auth JWT + `profiles.role = 'admin'` | Platform metrics, vendor suspension/activation, rider oversight, all deliveries/failed calls, read `audit_logs` | Cannot impersonate a customer to confirm a location |
| **`vendor`** | Supabase Auth JWT + `profiles.role = 'vendor'` + `vendors.profile_id` | Manage own vendor profile; CRUD own `customers` and `deliveries`; start/re-run verification; assign active riders; view transcripts/candidates for own deliveries | Cannot access other vendors' deliveries, customers, or verification sessions; cannot confirm a location on a customer's behalf; cannot mutate `audit_logs` |
| **`rider`** | Supabase Auth JWT + `profiles.role = 'rider'` + `riders.profile_id` | View own rider profile & availability; view **only deliveries currently assigned to them** (`deliveries.rider_id = rider.id`); view confirmed coordinates, landmarks, and clearly labeled unverified `original_description`; update delivery status & report location issues | Cannot view unassigned deliveries or other riders' deliveries; cannot view raw AI internal events; cannot mark an address as customer-confirmed |
| **`customer` (scoped session)** | **No Supabase Auth account required.** Scoped, expiring CSPRNG token (`token_hash` in `verification_sessions`) | Read safe summary of **only their own** active delivery (`reference`, vendor `business_name`, first name/display name, status); switch preferred language; submit messages & GPS; review candidates; explicitly confirm or reject destination | Cannot list deliveries, read other customers' sessions, assign riders, or access vendor/admin endpoints |

---

## 3. Canonical Enums & State Machines

### 3.1 Language Codes
- `en` (English), `yo` (Yorùbá), `pcm` (Nigerian Pidgin), `ha` (Hausa).
- All text fields must preserve UTF-8 NFC/NFD Yoruba diacritics and Hausa characters (`ɓ`, `ɗ`, `ƙ`, `ƴ`).

### 3.2 Address / Delivery Verification Status (`verification_status`)
Used on `addresses.verification_status` (and surfaced on delivery summaries & vendor/rider UI):

| DB Value | UI Label (`responsive-specs` / `UI.md`) | Meaning & Allowed Transitions |
|---|---|---|
| `pending` | Awaiting verification | Initial state when delivery/address is created; `latitude`/`longitude` MUST be `NULL`. -> `in_progress`, `needs_review`, `failed` |
| `in_progress` | In conversation | Active voice or web clarification underway. -> `candidate_found`, `awaiting_confirmation`, `needs_review`, `failed` |
| `candidate_found` | Location found | Geocoder returned ≥1 candidate; **still unverified**. -> `awaiting_confirmation`, `in_progress`, `needs_review`, `failed` |
| `awaiting_confirmation` | Awaiting confirmation | Candidate(s) or customer-shared GPS pin presented to customer for explicit approval. -> `confirmed`, `in_progress` (if rejected), `needs_review`, `failed` |
| `confirmed` | Confirmed by customer | **Terminal verified state** (unless invalidated/re-opened by admin/vendor explicitly via new session). Requires valid `verification_sessions.customer_confirmed = true` and `confirmed_at IS NOT NULL`. |
| `needs_review` | Needs review | Contradictory evidence, zero candidates, dropped call without input, or escalated to human/vendor. -> `in_progress`, `failed` |
| `failed` | Failed | Verification session expired/exhausted without resolution. -> `in_progress` (only on vendor re-run creating a new `verification_session`) |

**Invariant:** Neither the LLM nor a mapping API response may transition `verification_status` to `confirmed`.

### 3.3 Verification Session Status (`verification_sessions.session_status`)
`pending` → `collecting_information` → `awaiting_gps` / `awaiting_confirmation` → `confirmed` | `rejected` | `expired` | `escalated` | `failed`.

### 3.4 Delivery Status (`deliveries.status`)
Reconciles `PRD.md` §6.1I, `Database schema.md` §4.5, and `rider_delivery_110f55.png`:

| DB Value | Meaning | Allowed Next States |
|---|---|---|
| `awaiting_address` | Delivery created; destination not yet confirmed by customer | `address_confirmed`, `assigned` (only if vendor overrides dispatch—UI must warn unverified), `cancelled` |
| `address_confirmed` | Customer explicitly confirmed destination | `assigned`, `cancelled` |
| `assigned` | Rider assigned (`rider_id IS NOT NULL`) | `picked_up`, `cancelled` |
| `picked_up` | Rider collected parcel from vendor | `in_transit`, `delivery_failed` |
| `in_transit` | Rider en route to destination | `arrived`, `delivered`, `delivery_failed` |
| `arrived` | Rider arrived near confirmed pin (matches `rider_delivery_110f55.png`) | `delivered`, `delivery_failed` |
| `delivered` | Delivery completed (`completed_at` set) | Terminal |
| `delivery_failed` | Delivery could not be completed (e.g., inaccessible/issue reported) | `assigned`, `cancelled` |
| `cancelled` | Delivery cancelled by vendor/admin before completion | Terminal |

### 3.5 AI Conversation State (`conversations.current_state`)
`INITIALIZED`, `GREETING`, `LANGUAGE_SELECTION`, `COLLECTING_ADDRESS`, `EXTRACTING`, `NEEDS_CLARIFICATION`, `SEARCHING_LOCATION`, `AWAITING_GPS`, `AWAITING_CONFIRMATION`, `VERIFIED`, `ESCALATED`, `COMPLETED`, `FAILED` (per `WAMI-AI-003` §8.1).

---

## 4. Reconciled Database Schema (`supabase/migrations/`)

All tables use `UUID` primary keys (`gen_random_uuid()`), `TIMESTAMPTZ` timestamps (`created_at`, `updated_at`), strict `FOREIGN KEY` constraints, and Row Level Security (`ENABLE ROW LEVEL SECURITY`).

1. **`profiles`** (`id` PK -> `auth.users.id`, `full_name`, `email`, `phone_number`, `role` IN `('vendor','rider','admin')`, `preferred_language` IN `('en','yo','pcm','ha')`, `avatar_url`, `is_active`, `created_at`, `updated_at`).
2. **`vendors`** (`id` PK, `profile_id` UNIQUE FK -> `profiles.id`, `business_name`, `business_phone`, `business_email`, `business_address`, `default_language`, `notification_preferences` `JSONB`, `is_active`, `created_at`, `updated_at`).
3. **`riders`** (`id` PK, `profile_id` UNIQUE FK -> `profiles.id`, `vehicle_type`, `vehicle_registration`, `availability_status` IN `('available','busy','offline')`, `is_active`, `created_at`, `updated_at`).
4. **`customers`** (`id` PK, `vendor_id` **NOT NULL FK -> `vendors.id` [ADDED for tenant isolation]**, `full_name`, `phone_number`, `preferred_language` IN `('en','yo','pcm','ha')`, `created_at`, `updated_at`).
5. **`addresses`** (`id` PK, `customer_id` FK -> `customers.id`, `original_description` **TEXT NOT NULL (immutable once set)**, `country` DEFAULT `'NG'`, `state`, `city`, `neighbourhood`, `street`, `house_number`, `formatted_address`, `latitude` `DOUBLE PRECISION NULL`, `longitude` `DOUBLE PRECISION NULL`, `precision_type` (`rooftop|street|neighbourhood|gps|unknown`), `verification_status`, `source` (`customer_text|google_place_id|customer_gps|geocoder`), `confirmed_provider` `TEXT NULL`, `confirmed_place_id` `TEXT NULL`, `coords_cached_at` `TIMESTAMPTZ NULL`, `coords_expires_at` `TIMESTAMPTZ NULL` *(NULL for permanent `customer_gps`; `created + 30 days` for Google-derived coords)*, `confirmed_candidate_id` `UUID NULL`, `created_at`, `updated_at`).
6. **`deliveries`** (`id` PK, `reference` UNIQUE `TEXT` e.g. `WAMI-2026-00001`, `order_reference` **`TEXT NULL` [ADDED]**, `vendor_id` FK -> `vendors.id`, `customer_id` FK -> `customers.id`, `address_id` FK -> `addresses.id`, `rider_id` `UUID NULL` FK -> `riders.id`, `status` (see §3.4), `delivery_notes`, `created_at`, `updated_at`, `completed_at`).
7. **`address_landmarks`** (`id` PK, `address_id` FK -> `addresses.id`, `landmark_name`, `landmark_type`, `relationship`, `source` IN `('customer','ai')`, `confidence` `NUMERIC NULL`, `created_at`).
8. **`location_candidates`** (`id` PK, `address_id` FK -> `addresses.id`, `verification_session_id` FK -> `verification_sessions.id`, `provider`, `provider_place_id`, `formatted_address`, `area_name`, `latitude`, `longitude`, `source_type` IN `('geocoder','customer_gps')`, `coords_expires_at` `TIMESTAMPTZ NULL` *(+30 days for Google results; NULL for `customer_gps`)*, `match_score` `NUMERIC NULL`, `selected_by_customer` `BOOLEAN DEFAULT false`, `metadata` `JSONB`, `created_at`).
9. **`verification_sessions`** (`id` PK, `delivery_id` FK -> `deliveries.id`, `address_id` FK -> `addresses.id`, `session_status`, `verification_method` IN `('voice','web','voice_and_web','gps')`, **`token_hash` UNIQUE `TEXT NOT NULL` [ADDED]**, **`token_prefix` `TEXT NOT NULL` [ADDED]**, `customer_confirmed` `BOOLEAN DEFAULT false`, `confirmed_by_channel` `TEXT NULL`, `confirmed_at` `TIMESTAMPTZ NULL`, `expires_at` `TIMESTAMPTZ NOT NULL`, `revoked_at` `TIMESTAMPTZ NULL`, `created_at`, `updated_at`).
10. **`rider_assignments`** (**[ADDED to match ER diagram]** `id` PK, `delivery_id` FK -> `deliveries.id`, `rider_id` FK -> `riders.id`, `assigned_by_profile_id` FK -> `profiles.id`, `status` IN `('active','reassigned','unassigned')`, `notes`, `assigned_at`, `ended_at`).
11. **`conversations`** (`id` PK, `delivery_id` FK -> `deliveries.id`, `customer_id` FK -> `customers.id`, `verification_session_id` FK -> `verification_sessions.id`, `channel` IN `('voice','web','sms')`, `language` IN `('en','yo','pcm','ha')`, `current_state`, `status` IN `('active','completed','failed')`, `started_at`, `ended_at`, `created_at`).
12. **`messages`** (`id` PK, `conversation_id` FK -> `conversations.id`, `sender` IN `('customer','assistant','system')`, `content`, `language`, `input_type` IN `('text','speech_transcription','dtmf')`, `created_at`).
13. **`ai_events`** (`id` PK, `conversation_id` FK -> `conversations.id`, `event_type`, `provider`, `model`, `input_summary` `JSONB`, `output_data` `JSONB`, `latency_ms`, `token_usage` `JSONB`, `success`, `error_code` `TEXT NULL`, `created_at`).
14. **`voice_calls`** (`id` PK, `conversation_id` FK -> `conversations.id`, `verification_session_id` FK -> `verification_sessions.id`, `provider`, `provider_call_id` UNIQUE, `phone_number`, `call_status`, `failure_reason` `TEXT NULL`, `duration_seconds`, `idempotency_key` UNIQUE `TEXT NULL`, `started_at`, `ended_at`, `created_at`).
15. **`webhook_events`** (**[ADDED for webhook idempotency]** `id` PK, `provider`, `provider_event_id`, `event_type`, `signature_valid` `BOOLEAN`, `payload_summary` `JSONB`, `processed_at`, UNIQUE(`provider`, `provider_event_id`)).
16. **`notifications`** (`id` PK, `profile_id` FK -> `profiles.id`, `delivery_id` FK -> `deliveries.id`, `title`, `message`, `notification_type`, `is_read`, `created_at`).
17. **`audit_logs`** (`id` PK, `actor_id` `UUID NULL`, `actor_role` `TEXT`, `action`, `entity_type`, `entity_id` `UUID`, `metadata` `JSONB`, `created_at`). Append-only for application users.

---

## 5. Authoritative REST API Contract (`/api/v1`)

All endpoints return the standard envelope from `WAMI-API-005` §3.4: `{ "success": bool, "message": str, "data": ..., "meta": ... }` or `{ "success": false, "message": str, "error": { "code": str, "details": ... } }`.

| Group | Method & Path | Auth | Purpose |
|---|---|---|---|
| **Health** | `GET /api/v1/health` | Public | Service & DB readiness check (no secrets) |
| **Auth & Profile** | `GET /api/v1/auth/me` | JWT | Current authenticated profile + vendor/rider context |
| | `PATCH /api/v1/profiles/me` | JWT | Update `full_name`, `phone_number`, `preferred_language` (never `role`) |
| **Vendors** | `POST /api/v1/vendors` | JWT (`vendor`) | Create/onboard vendor profile |
| | `GET /api/v1/vendors/me` | JWT (`vendor`) | Get vendor business profile & dashboard summary stats |
| | `PATCH /api/v1/vendors/me` | JWT (`vendor`) | Update business info, default language, notification prefs |
| **Customers** | `POST /api/v1/customers` | JWT (`vendor`) | Create vendor-scoped customer record |
| | `GET /api/v1/customers/{customer_id}` | JWT (`vendor`) | Get customer (enforcing `customers.vendor_id == vendor.id`) |
| | `PATCH /api/v1/customers/{customer_id}` | JWT (`vendor`) | Update vendor-scoped customer |
| **Deliveries** | `POST /api/v1/deliveries` | JWT (`vendor`) | Create delivery + customer + initial `addresses` (`original_description` preserved) |
| | `GET /api/v1/deliveries` | JWT (`vendor`/`admin`) | Paginated delivery list filtered by `status`, `verification_status`, `search`, date |
| | `GET /api/v1/deliveries/{delivery_id}` | JWT (`vendor`/`admin`) | Delivery detail + transcript + landmarks + candidates + verification status |
| | `PATCH /api/v1/deliveries/{delivery_id}` | JWT (`vendor`) | Update permitted delivery fields (`delivery_notes`, `order_reference`) |
| | `POST /api/v1/deliveries/{delivery_id}/cancel` | JWT (`vendor`/`admin`) | Cancel eligible delivery |
| | `POST /api/v1/deliveries/{delivery_id}/assign-rider` | JWT (`vendor`/`admin`) | Assign active rider, create `rider_assignments` row, notify rider |
| **Verification (Vendor)** | `POST /api/v1/deliveries/{delivery_id}/verification-sessions` | JWT (`vendor`) | Start verification session + generate scoped `/verify/{token}` link; optionally trigger call |
| | `GET /api/v1/verification/sessions/{session_id}` | JWT (`vendor`/`admin`) | Get session status & attempts |
| | `GET /api/v1/verification/history` | JWT (`vendor`) | Paginated verification attempt log for `Verification History` screen |
| | `POST /api/v1/verification/sessions/{session_id}/escalate` | JWT (`vendor`/`admin`) | Escalate unresolved session to `needs_review` |
| **Customer Public Flow** | `GET /api/v1/public/verify/{token}` | **Scoped Token** | Load Step 1–4 context (delivery ref, vendor name, status, messages, candidates) |
| | `PATCH /api/v1/public/verify/{token}/language` | **Scoped Token** | Set/switch customer language (`en`, `yo`, `pcm`, `ha`) |
| | `POST /api/v1/public/verify/{token}/messages` | **Scoped Token** | Submit customer text description/reply -> runs orchestrator -> returns AI reply, clues, candidates |
| | `POST /api/v1/public/verify/{token}/gps` | **Scoped Token** | Submit consented browser GPS (`lat`, `lon`, `accuracy_meters`) -> creates `customer_gps` candidate |
| | `POST /api/v1/public/verify/{token}/confirm` | **Scoped Token** | Explicitly confirm `candidate_id` (`confirmation: true`) -> marks `confirmed` + updates delivery |
| | `POST /api/v1/public/verify/{token}/reject` | **Scoped Token** | Reject candidate(s) & return session to `collecting_information` or `needs_review` |
| **Address / Location** | `POST /api/v1/addresses/extract` | JWT (`vendor`/`admin`) | Direct address extraction test/utility endpoint |
| | `POST /api/v1/locations/search` | JWT (`vendor`/`admin`) | Direct mapping candidate search utility endpoint |
| **Voice & Webhooks** | `POST /api/v1/voice/calls` | JWT (`vendor`) | Initiate outbound call (requires `Idempotency-Key` header) |
| | `GET /api/v1/voice/calls/{call_id}` | JWT (`vendor`/`admin`) | Get call status & failure reason |
| | `POST /api/v1/voice/webhooks/{provider}` | **Provider Signature** | Idempotent telephony callback handler |
| **Riders** | `GET /api/v1/riders` | JWT (`vendor`/`admin`) | List available active riders for assignment |
| | `GET /api/v1/riders/me` | JWT (`rider`) | Get rider profile |
| | `PATCH /api/v1/riders/me/availability` | JWT (`rider`) | Update `available | busy | offline` |
| | `GET /api/v1/riders/me/deliveries` | JWT (`rider`) | List deliveries assigned to this rider |
| | `GET /api/v1/riders/deliveries/{delivery_id}` | JWT (`rider`) | Delivery detail (confirmed pin separate from unverified `original_description`) |
| | `POST /api/v1/riders/deliveries/{delivery_id}/status` | JWT (`rider`) | Update status (`picked_up`, `in_transit`, `arrived`, `delivered`, `delivery_failed`) |
| | `POST /api/v1/riders/deliveries/{delivery_id}/report-issue` | JWT (`rider`) | Report inaccessible/incorrect location -> flags `needs_review` + audit log |
| **Notifications** | `GET /api/v1/notifications` | JWT | List user notifications |
| | `PATCH /api/v1/notifications/{notification_id}/read` | JWT | Mark notification read |
| **Admin** | `GET /api/v1/admin/overview` | JWT (`admin`) | Platform-wide KPIs & recent operational queue |
| | `GET /api/v1/admin/vendors` / `PATCH /api/v1/admin/vendors/{id}/status` | JWT (`admin`) | List & suspend/activate vendor accounts |
| | `GET /api/v1/admin/riders` | JWT (`admin`) | List rider accounts |
| | `GET /api/v1/admin/failed-calls` | JWT (`admin`) | List failed calls, speech fallbacks, and rider problem reports |
| | `GET /api/v1/admin/audit-logs` | JWT (`admin`) | Paginated immutable audit log |

---

## 6. Scoped Customer Verification Token Security Contract

1. **Generation:** FastAPI generates `raw_token = secrets.token_urlsafe(32)` (`256 bits` entropy). Only `token_hash = sha256(f"{VERIFICATION_TOKEN_PEPPER}:{raw_token}")` and `token_prefix = raw_token[:8]` are stored in `verification_sessions`.
2. **Delivery:** Customer receives `https://<web-origin>/verify/<raw_token>` (via SMS/WhatsApp/in-demo link). Never place customer phone numbers, emails, or coordinates in the URL.
3. **Validation:** Every `/api/v1/public/verify/{token}*` request:
   - Computes `token_hash` in constant time and looks up `verification_sessions`.
   - Rejects (`404`/`410`) if not found, `revoked_at IS NOT NULL`, or `expires_at < now()`.
   - Enforces IP + token-prefix rate limiting (`429 RATE_LIMIT_EXCEEDED`).
   - Returns **minimum necessary context**: delivery `reference`, vendor `business_name`, customer first name only, `session_status`, `language`, conversation messages, and location candidates. Never returns vendor internal stats or other deliveries.
4. **Re-run / Revocation:** When a vendor clicks **Re-run AI Verification / Call**, the backend revokes any prior unconfirmed session token (`revoked_at = now()`) before issuing a new session, while preserving historical messages/events for `Verification History`.

---

## 7. Decisions Requiring Project Owner Approval

1. Approve the reconciled enums (`verification_status`, `delivery_status`, `session_status`) and canonical `en | yo | pcm | ha` language codes.
2. Approve the added schema elements (`customers.vendor_id`, `deliveries.order_reference`, `verification_sessions.token_hash`, `rider_assignments`, `webhook_events`).
3. Approve the reconciled `/api/v1` endpoint list—specifically the `/api/v1/public/verify/{token}/*` namespace for customer verification links and the `/api/v1/admin/*` endpoints.

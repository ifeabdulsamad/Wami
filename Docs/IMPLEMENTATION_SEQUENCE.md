# Wámi AI — Reconciled Implementation Sequence & UI Phasing

**Status:** Approved Implementation Sequence (2026-12-17)  
**Date:** 2026-12-17  
**Reconciles:** `Implementation Task Breakdown.md` (`T-001..T-025`), `vertical-slice-implementation-plan.md` (`Slice 0..10`), `IMplimentation roadmap.md`, and `Docs/Design/responsive-specs.md` (15 approved screens).

---

## 1. Confirmed Facts & Existing Requirements
- **Confirmed fact:** All 25 tasks (`T-001..T-025`) in `state.md` are currently unimplemented (codebase is spec + UI design only). Only `T-001` (this audit & reconciliation) has been executed.
- **Existing project requirements:**
  - Build in vertical slices, keeping frontend and backend tasks cleanly separated behind agreed API contracts (`vertical-slice-implementation-plan.md` §3).
  - Preserve all 15 frozen UI screens and `Docs/Design/responsive-specs.md`; do **not** reintroduce `Customers` in the vendor sidebar; keep `Admin Dashboard` in product scope.
  - Only one contributor/agent edits a task/file boundary at a time (`AGENTS.md` §8; `development-workflow-and-agent-coordination.md` §3).

---

## 2. UI Screen Allocation Across MVP Phases

| Phase Group | Screens Included (Preserving Frozen Designs) | Notes / Prerequisites |
|---|---|---|
| **MVP Core Operational Slice (13 screens + Voice Controls)** | 1. `Authentication (Sign In)` (`authentication/code.html`)<br>2. `Vendor Registration` (`vendor_registration/code.html`)<br>3. `Vendor Dashboard` (`vendor_dashboard_0e3704.png`, *without `Customers` sidebar link*)<br>4. `Create Delivery` (`create_delivery_36413f.png`, wrapped in responsive `VendorShell`)<br>5. `Vendor Deliveries List` (`vendor_deliveries_list/code.html`, `lg:` table breakpoint)<br>6. `Vendor Delivery Detail` (`vendor_delivery_detail/code.html`, incl. live call status & re-run CTA)<br>7. `Verification History` (`verification_history/code.html`)<br>8. `Vendor Settings` (`vendor_settings/code.html`)<br>9. `Customer Verification Intro (Step 1/4)` (`customer_verification_introduction/code.html`)<br>10. `Customer Conversation (Step 2/4)` (`customer_conversation_a5e3db.png`, `max-w-md` `CustomerShell`)<br>11. `Location Confirmation (Step 3/4)` (`location_confirmation_d708ef.png`, `max-w-md` `CustomerShell` + MapLibre)<br>12. `Verification Success (Step 4/4)` (`verification_success/code.html`)<br>13. `Rider Delivery` (`rider_delivery_110f55.png`, `max-w-md` `RiderShell` + assigned deliveries list route `/rider/deliveries`) | Strip design-only `State:` preview bars and wire real loading/empty/error states.<br>Text/web verification (`Phase 3`) ships first so the shared orchestrator works immediately, and Voice Calling (`Phase 5B`) integrates directly into that same engine inside MVP. |
| **MVP Oversight & Public Entry (2 remaining screens)** | 14. `Admin Dashboard` (`admin_dashboard/code.html`)<br>15. `Landing Page` (implemented from `UI.md` SCREEN 01 + approved design tokens) | All 15 screens remain in scope and are tested at mobile, tablet, and desktop widths. |

---

## 3. Recommended Phase-by-Phase Execution Plan

### Gate 0 — Approval & Baseline Sync (Prerequisite to All Code)
- **Owner:** Project Owner + Antigravity
- **Scope:** Approve `ARCHITECTURE_DECISIONS.md`, `SPECIFICATION_RECONCILIATION.md`, `PROVIDER_EVALUATION.md`, `IMPLEMENTATION_SEQUENCE.md`, and `DEVELOPMENT_SETUP.md`; commit baseline docs + `.gitignore`; create `integration` branch from `main`; update `state.md`.

### Phase 0 — Monorepo & CI Foundation (`T-002`, `T-003` / `Slice 0`)
- **T-002 (Antigravity):** Initialize root `package.json` (npm workspaces), `apps/web` (Next.js + Tailwind design tokens extracted from `Docs/Design/*/code.html`), `apps/api` (FastAPI + `uv`/`pyproject.toml` pinning Python 3.12/3.13 + `GET /api/v1/health`), `packages/api-contracts`, `supabase/` initial migrations (from `SPECIFICATION_RECONCILIATION.md`), and `.env.example` templates.
- **T-003 (Hermes):** Add ruff/mypy/pytest (backend) and eslint/tsc/vitest (frontend) + `.github/workflows/ci.yml`; verify clean setup in WSL.

### Phase 1 — App Shell, Auth & Multi-Tenant Isolation (`T-004`, `T-005`, `T-006` / `Slices 1–2`)
- **T-005 (Hermes):** Supabase Auth JWT validation in FastAPI, `GET /api/v1/auth/me`, `PATCH /api/v1/profiles/me`, `POST /api/v1/vendors`, `GET/PATCH /api/v1/vendors/me`, auth failure tests.
- **T-006 (Hermes):** Role guards (`vendor`, `rider`, `admin`), tenant isolation (`vendors.profile_id`, `customers.vendor_id`), Supabase RLS policies & cross-tenant access tests.
- **T-004 (Antigravity):** Responsive `VendorShell`, `CustomerShell`, `RiderShell`, shared UI components (`WamiLogo`, `AdireStripe`, `StatusBadge`, `CardUnverified`, `CardVerified`), plus `Authentication` & `Vendor Registration` pages.

### Phase 2 — Delivery Management (`T-007`, `T-008` / `Slice 3`)
- **T-007 Backend (Hermes):** `POST /api/v1/deliveries` (creates `customers` + `addresses` with immutable `original_description` + `deliveries`), `PATCH /api/v1/deliveries/{id}`, `POST /api/v1/deliveries/{id}/cancel`.
- **T-007/T-008 Frontend (Antigravity):** `Vendor Dashboard`, `Create Delivery` 4-step form, `Vendor Deliveries List`, `Vendor Delivery Detail`, `Vendor Settings` (wired to real backend data).

### Phase 3 — Core Clarification, Candidate Search & Explicit Confirmation (`T-009`..`T-014` / `Slices 4–6`)
- **T-009 (Hermes):** Deterministic verification state machine & delivery state transition validator + `audit_logs` writer + scoped token generator (`token_hash`, `expires_at`, revocation).
- **T-011 (Hermes):** `POST /api/v1/deliveries/{id}/verification-sessions`, `GET /api/v1/verification/history`, and scoped customer endpoints (`GET /public/verify/{token}`, `PATCH /language`, `POST /messages`, `POST /gps`, `POST /confirm`, `POST /reject`).
- **T-012 (Hermes):** `LLMProvider` abstraction + `AwaariProvider` (and approved fallback) + Pydantic clue extraction + central orchestrator (bounded clarification questions, zero hallucinated coords).
- **T-013 (Hermes):** `MapsProvider` abstraction + approved geocoder/places adapter + `location_candidates` normalization & persistence rules.
- **T-010 & T-014 Frontend (Antigravity):** `Customer Verification Intro (1/4)`, `Customer Conversation (2/4)`, `Location Confirmation (3/4)` (interactive MapLibre map + candidate cards + GPS share + explicit `Yes, Confirm This Location`), `Verification Success (4/4)`, and `Verification History`.

### Phase 4 — Rider Assignment & Delivery Execution (`T-015`, `T-016` / `Slice 7`)
- **T-015 (Hermes):** `GET /api/v1/riders`, `POST /api/v1/deliveries/{id}/assign-rider`, `rider_assignments` history, and `/api/v1/riders/*` endpoints enforcing `rider_id` isolation & status transitions (`picked_up`, `in_transit`, `arrived`, `delivered`, `delivery_failed`) + `report-issue`.
- **T-016 (Antigravity):** `Rider Delivery` mobile view + `/rider/deliveries` assigned list, showing solid Emerald `CONFIRMED DESTINATION` strictly separate from dashed `ORIGINAL DESCRIPTION, NOT VERIFIED`.

### Phase 5 — Multilingual Evaluation (`T-017`, `T-018` / `Slice 8`)
- **T-017 & T-018 (Hermes + Owner review):** Versioned Nigerian location dataset across `en`, `yo`, `pcm`, `ha` (including Yoruba tone marks, Tanke/Oja Oba/Ilorin examples, code-switching, ambiguity); prompt refinements and measured accuracy report.

### Phase 6 — MVP Voice Calling (Africa's Talking), Admin Console & Landing Page (`T-019`..`T-022` / `Slice 9` + Remaining 2 Screens)
- **T-019 (Hermes):** Execute Africa's Talking Voice Sandbox evaluation (`voice.sandbox.africastalking.com/call`, XML `<Say>`/`<Play>`/`<GetDigits>`, secret Callback URL auth) and document live Nigerian `+234` virtual number prerequisites (without claiming sandbox tests prove live PSTN behavior).
- **T-020 (Hermes):** `POST /api/v1/voice/calls` (idempotent), authenticated `POST /api/v1/voice/webhooks/africastalking`, call lifecycle & automatic `/verify/{token}` web-link fallback on call failure/interruption.
- **T-021 (Antigravity + Hermes):** Connect STT/TTS turns to the shared Conversation Orchestrator.
- **T-022 + Admin + Landing (Antigravity + Hermes):** Wire call status/retry UX in `Vendor Delivery Detail` & `Create Delivery`, implement `/api/v1/admin/*` + `Admin Dashboard`, and implement `Landing Page` from `UI.md` SCREEN 01 + approved design tokens.

### Phase 7 — Security Audit, E2E Validation & Demo Readiness (`T-023`..`T-025` / `Slice 10`)
- **T-023 (Hermes):** Cross-tenant, rider-isolation, token-expiry, webhook-signature, and PII log hygiene audit.
- **T-024 (Antigravity):** Playwright E2E suite across mobile (`390px`) and desktop (`1280px`) covering Vendor → Customer (text & call fallback) → Rider, plus failure states.
- **T-025 (Owner + Antigravity):** Rehearse synthetic Ilorin restaurant demo + backup text-only demo path.

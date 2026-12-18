# Wámi AI - ADR-008: Open Conflicts and Scope Reset

**Status:** Proposed (awaiting Project Owner approval)  
**Date:** 2026-12-18  
**Supersedes if approved:** ADR-004 item 1 (voice inside the MVP)

---

## Context

Two things changed on 2026-12-18.

1. The team did not register for Kwara AI Summit 2.0 (18 to 19 December 2026). The
   48-hour demo constraint is gone and Wámi AI is being built as a product.
2. Reviewing the specification set on 2026-12-17 surfaced nine conflicts that were never
   settled in writing. They sit directly in front of the schema migration, the verification
   state machine, and the API contract.

Nothing in this document is approved yet. Each item carries a recommendation so the owner
can accept, reject, or amend it in one pass instead of nine conversations.

---

## Decisions proposed

### D-1 Canonical enumerations

**Conflict.** `Docs/Design/responsive-specs.md` section 6.3 and `Database schema.md` section
4.5 still list pre-reconciliation values (`unverified | in_progress | confirmed |
needs_review | failed`, and delivery statuses `pending` and `failed`).

**Proposal.** `Docs/SPECIFICATION_RECONCILIATION.md` sections 3 and 4 are the single source.
Correct both older files in a docs commit so nobody codes the retired enum by accident.

### D-2 Dead paths in older documents

**Conflict.** `README.md` and `IMplimentation roadmap.md` point at `docs/10-...`, `docs/11-...`
and `services/api`. The real layout is `Docs/` and `apps/api`.

**Proposal.** `README.md` was corrected in `T-002`. Leave the root specification documents as
historical record and add a one line pointer at the top of `IMplimentation roadmap.md`.
Do not rewrite 25k characters of specification text.

### D-3 One address per delivery, or many

**Conflict.** `deliveries.address_id` is a single foreign key; the `ARCHITECTURE.md` entity
diagram shows `DELIVERIES ||--o{ ADDRESSES`.

**Proposal.** One address row per delivery attempt.

- While an address is unconfirmed, re-running verification updates the same row.
- Once an address reaches `confirmed` it is immutable.
- A later re-verification creates a new `addresses` row and repoints `deliveries.address_id`,
  leaving the previous row and its confirmation event intact for audit.
- No code path treats more than one address as current for a delivery.

### D-4 Coordinate expiry after 30 days

**Conflict.** ADR-003 allows caching Google-derived coordinates for 30 days
(`coords_expires_at`). Nothing defines what a rider sees on day 31.

**Proposal.** The confirmed `place_id` is the durable artifact; coordinates are a cache.

- `customer_gps` coordinates never expire.
- Google-derived coordinates: when `coords_expires_at` passes, refresh via `place_id`.
- If the refresh fails, the delivery is flagged `needs_review` and the rider sees the
  `place_id`, the landmark list, and the original description in unverified styling.
- Stale coordinates are never presented as a confirmed destination.

### D-5 Vendor override from `awaiting_address` to `assigned`

**Conflict.** The transition is allowed as a vendor override with a UI warning, but no field
and no audit record are defined.

**Proposal.** Assigning a rider while `verification_status != confirmed` requires
`override_reason` (minimum 10 characters), writes an `audit_logs` row with actor and reason,
and renders the warning in `Vendor Delivery Detail`. Overrides appear in the admin audit log.

### D-6 Vendor to staff ratio

**Conflict.** `Database schema.md` models `profiles -> vendors` 1:1; `technical-architecture.md`
mentions vendor staff.

**Proposal.** Keep 1:1 for the MVP, as ADR-005 already recommends. Multi-staff is a post-MVP
change that does not break `vendor_id` ownership.

### D-7 Voice scope

**Conflict.** `PRD.md` makes real calls part of the MVP, `PROVIDER_EVALUATION.md` suggests
deferring telephony, ADR-004 keeps it in the MVP. There is no Awarri key, no Nigerian
virtual number, and no Africa's Talking account.

**Proposal.** Voice leaves the MVP.

- Build the text and web channel first: conversation, candidates, explicit confirmation,
  rider handoff.
- Keep the provider seams (`LLMProvider`, `MapsProvider`, telephony adapter boundary) so
  voice can be added later without changing the state machine.
- Revisit when a funded telephony account and a `+234` number exist. Africa's Talking sandbox
  testing does not prove live PSTN behaviour.

### D-8 Seed data

**Conflict.** No definition of demo data exists. `IMPLEMENTATION_SEQUENCE.md` mentions a
`seed.sql` with Tanke and Oja Oba examples, without content.

**Proposal.** Hermes authors `supabase/seed.sql` alongside the first migration:

- 1 vendor in Tanke, Ilorin
- 3 customers
- 5 deliveries across real Ilorin landmarks (Tanke, Oja Oba, Challenge, Fate, Unity Road)
- 2 riders, 1 platform admin
- All rows synthetic and marked as such

### D-9 Hackathon framing

**Conflict.** `README.md`, `state.md` and the roadmap describe the project as built for the
18 to 19 December hackathon.

**Proposal.** Describe Wámi AI as a product under build and record that the hackathon was
skipped. Roadmap milestones keep their content; their order is still valid without a clock.

### D-10 Milestones without a clock

**Proposal.**

| Milestone | Content | Tasks |
|---|---|---|
| M1 The smallest usable loop | Schema, auth, tenant isolation, verification state machine, session and message API, orchestrator with fake provider | T-005, T-006, T-009, T-011, T-012 |
| M2 Location evidence | Maps adapter, candidate normalisation, confirmation flow | T-013, T-014 |
| M3 Vendor and rider surfaces | Delivery creation, lists, rider handoff | T-007, T-008, T-015, T-016 |
| M4 Hardening and evaluation | Multilingual eval, security review, end to end validation | T-017, T-018, T-023, T-024 |
| M5 Voice | Telephony evaluation, calls, speech, fallback | T-019 to T-022 |

M1 is the first milestone that a real vendor could use on a single delivery.

### D-11 `call_status` vocabulary

**Conflict.** The migration defines `call_status` values
(`initiated, ringing, answered, completed, failed, no_answer, busy, incomplete`) that
appear in no approved specification, which lists the column without values.

**Proposal.** Keep them as the proposed vocabulary for the voice phase and mirror them in
`packages/api-contracts`. They are unused while D-7 holds, so approving or replacing them
later costs nothing.

---

## Still blocked on the Project Owner

1. Awarri API key, base URL, model ID, or approval of a fallback LLM.
2. Google Maps key, or approval of the Nominatim dev fallback as the only provider for now.
3. A hosted development Supabase project, or the Supabase CLI plus Docker locally.
4. Confirmation of 1:1 `profiles -> vendors` for the MVP (D-6).
5. Confirmation of the 24-hour verification token TTL and the SHA-256 hashed token design
   (ADR-005).
6. Approval or rejection of D-1 to D-10 above.

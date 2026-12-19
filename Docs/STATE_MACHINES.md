# Wámi AI — State Machines

**Status:** Implemented in `apps/api/app/domain/verification.py`; edge lists await owner sign-off  
**Date:** 2026-12-18  
**Source:** `Docs/SPECIFICATION_RECONCILIATION.md` sections 3 and 4, `AI AGENT ARCHITECTURE AND TOOL SPECIFICATIONS.md` section 8.2, `API specification and integration.md` section 12.

The specifications fix the state names. They do not fix every allowed edge, so the edges
below are defined here once, tested, and flagged for approval rather than being scattered
through route handlers.

## 1. The one rule that matters

Only an explicit customer decision can move anything to `confirmed` or `VERIFIED`.

- `actor` must be `customer` and `explicit_confirmation` must be `true`. Both are required.
- A model response, a geocoder result, a completed phone call, a vendor click and an admin
  action cannot confirm a destination. They raise `ConfirmationRequired`.
- Model output is restricted further: `actor=ai` may only reach the targets listed in
  section 6. Everything else raises `ActorNotPermitted`.

This is enforced in Python, not in a prompt, so it holds when the model is wrong, confused,
or manipulated by the message it is reading.

## 2. verification_status (address)

| From | Allowed to |
|---|---|
| pending | in_progress, needs_review, failed |
| in_progress | candidate_found, needs_review, failed |
| candidate_found | awaiting_confirmation, in_progress, needs_review, failed |
| awaiting_confirmation | confirmed, in_progress, needs_review, failed |
| needs_review | in_progress, failed |
| failed | in_progress |
| confirmed | none (terminal) |

`confirmed` is terminal on purpose. A later re-verification creates a new `addresses` row
and repoints the delivery (ADR-008 D-3), which is also why the database freezes a confirmed
row.

## 3. session_status (verification session)

| From | Allowed to |
|---|---|
| pending | collecting_information, expired, failed |
| collecting_information | awaiting_gps, awaiting_confirmation, escalated, expired, failed |
| awaiting_gps | collecting_information, awaiting_confirmation, escalated, expired, failed |
| awaiting_confirmation | confirmed, rejected, collecting_information, escalated, expired, failed |
| rejected | collecting_information, escalated, expired |
| escalated | collecting_information, failed |
| confirmed | none (terminal) |
| expired | none (terminal) |
| failed | none (terminal) |

`expired` is terminal: re-opening an expired session would reuse a dead token. The vendor
starts a new session, which revokes the old token and preserves the history.

## 4. conversation_state

From the diagram in `AI AGENT ARCHITECTURE AND TOOL SPECIFICATIONS.md` section 8.2, with
`AWAITING_GPS` inserted because the state list in the reconciliation document includes it.

| From | Allowed to |
|---|---|
| INITIALIZED | GREETING, FAILED |
| GREETING | LANGUAGE_SELECTION, COLLECTING_ADDRESS, FAILED |
| LANGUAGE_SELECTION | COLLECTING_ADDRESS, FAILED |
| COLLECTING_ADDRESS | EXTRACTING, FAILED |
| EXTRACTING | NEEDS_CLARIFICATION, SEARCHING_LOCATION, FAILED |
| NEEDS_CLARIFICATION | COLLECTING_ADDRESS, ESCALATED, FAILED |
| SEARCHING_LOCATION | AWAITING_CONFIRMATION, AWAITING_GPS, NEEDS_CLARIFICATION, FAILED |
| AWAITING_GPS | AWAITING_CONFIRMATION, NEEDS_CLARIFICATION, FAILED |
| AWAITING_CONFIRMATION | VERIFIED, NEEDS_CLARIFICATION, ESCALATED, FAILED |
| VERIFIED | COMPLETED |
| ESCALATED | COMPLETED, FAILED |
| COMPLETED | none (terminal) |
| FAILED | none (terminal) |

`GREETING` to `VERIFIED` is rejected, which is the example the specification gives.

## 5. delivery_status

| From | Allowed to |
|---|---|
| awaiting_address | address_confirmed, cancelled |
| address_confirmed | assigned, awaiting_address, cancelled |
| assigned | picked_up, awaiting_address, cancelled |
| picked_up | in_transit, delivery_failed |
| in_transit | arrived, delivery_failed |
| arrived | delivered, delivery_failed |
| delivered | none (terminal) |
| delivery_failed | none (terminal) |
| cancelled | none (terminal) |

Moving `awaiting_address` to `address_confirmed` requires `verified_address=True`. A vendor
override that assigns a rider before confirmation goes through the audited path in ADR-008
D-5, not through this function.

## 6. What the model may cause

| Field | Targets the AI actor may reach |
|---|---|
| verification_status | candidate_found, needs_review, failed |
| session_status | awaiting_gps, escalated, failed |
| conversation_state | NEEDS_CLARIFICATION, SEARCHING_LOCATION, AWAITING_GPS, ESCALATED, FAILED |

Notably absent: `awaiting_confirmation`. Deciding that a candidate is ready to present is a
backend decision after candidate search, not something the model asserts about itself.

## 7. Edges that need owner sign-off

These are my definitions, not quoted from a specification. Approve or change them here
before the routes are written.

1. `failed` to `in_progress` on verification_status, so a retry is possible without a new
   address row.
2. `rejected` to `collecting_information` on session_status, so a customer who rejects every
   candidate can keep talking instead of starting a new session.
3. Reversal edges: `address_confirmed` and `assigned` back to
   `awaiting_address`, for a rider unassigned or a re-verification. If the owner prefers
   strict forward-only delivery flow, these two edges get removed and the delivery must be
   cancelled and recreated.
4. `AWAITING_GPS` edges in the conversation machine, which the spec diagram omits.
5. `escalated` to `collecting_information`, allowing a vendor to reopen a session sent for
   review.

## 8. Audit trail

Every transition is expected to write an `audit_logs` row with `field`, `from`, `to` and
the actor. `apps/api/app/domain/audit.py` builds those records and refuses keys such as
`phone_number`, `raw_token`, `latitude`, `longitude` and `original_description`, so a full
customer message or a live token cannot leak into the log by accident.

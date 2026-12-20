# Rider flow (T-015)

What the rider half of the product does, which rules are enforced in code rather than in
the UI, and why each rule sits where it does.

## The shape

A vendor assigns a delivery to a rider. The rider sees only their own deliveries, reports
the execution status (`picked_up`, `in_transit`, `arrived`, `delivered`,
`delivery_failed`) and can report an issue. The customer never talks to the rider, and the
rider never confirms an address.

## Endpoints

Vendor (bearer token or development bypass, role `vendor`):

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/v1/riders` | riders to choose from, optional `availability` filter |
| POST | `/api/v1/deliveries/{id}/assign-rider` | assign or reassign, body `rider_id`, optional `notes`, optional `override_reason` |
| GET | `/api/v1/deliveries/{id}/rider-assignments` | assignment history for one delivery, newest first |

Rider (role `rider`):

| Method | Path | Purpose |
|---|---|---|
| POST | `/api/v1/riders` | register the calling account as a rider (creates `profiles` + `riders`) |
| GET | `/api/v1/riders/me` | own rider row |
| PATCH | `/api/v1/riders/me` | `available` or `offline` |
| GET | `/api/v1/riders/me/deliveries` | actively assigned deliveries |
| GET | `/api/v1/riders/me/deliveries/{id}` | one of them, 404 for anything else |
| POST | `/api/v1/riders/me/deliveries/{id}/status` | report an execution status |
| POST | `/api/v1/riders/me/deliveries/{id}/report-issue` | a note of at least 10 characters |

`GET /api/v1/riders` is the vendor list and `POST /api/v1/riders` is the rider
self-registration on the same path. They are separate methods with separate role checks.

## Rules, and where they live

All of them are in `apps/api/app/domain/rider.py`, as pure functions over rows the endpoint
already fetched. The endpoints translate them; nothing depends on the screen being correct.

- **A rider must be active and available.** `busy` and `offline` riders are refused with
  409. `busy` is never self-service: only an assignment sets it.
- **The delivery must be in a status that can take a rider.** `address_confirmed` is the
  ordinary path, `assigned` means a reassignment. Anything else is 409.
- **Assigning before the customer confirmed is a vendor override** (ADR-008 D-5). It
  requires `override_reason` of at least 10 characters, is written to `audit_logs` with
  `override: true` and the reason, and is refused with a message that names the field
  when the reason is missing.
- **One active assignment per delivery.** The database enforces it with a partial unique
  index. The endpoint closes the previous row as `reassigned` with `ended_at` before it
  inserts the new one, and frees the previous rider only when it is a different person.
- **The rider's transition chain is the delivery state machine.** `assigned -> picked_up
  -> in_transit -> arrived -> delivered` with `delivery_failed` available from `picked_up`
  onwards. A rider cannot skip a step, set `assigned` or `cancelled`, or reopen a
  finished delivery.
- **A terminal status closes the assignment and frees the rider** in the same request. If
  it did not, the rider would stay `busy` with nothing to do and the delivery would keep
  an active assignment the unique index would refuse to replace.
- **Reporting an issue does not end the job.** It writes an `audit_logs` row
  (`delivery.issue_reported`) and leaves the delivery and the assignment as they are.
- **The rider cannot go offline while holding a delivery.** 409.
- **Isolation is server side.** The server key bypasses RLS, so every rider route loads the
  caller's active assignments and compares `rider_id` before it reads or writes. Another
  rider's delivery is a 404, not a 403, so the route never confirms an id exists. A vendor
  account calling any rider route gets 403.
- **The confirmed destination and the original words are separate fields.** The rider
  payload has `confirmed_destination` (address, coordinates, precision) only when
  `verification_status == confirmed`, and always carries `original_description` verbatim.
  A screen cannot render unverified text as confirmed without deliberately lying.

## What is deliberately absent

- **No coordinates from the rider.** The rider reports statuses, not positions; GPS from a
  rider is not part of this task and the schema has no place for it yet.
- **No rider-to-customer contact data beyond name and phone.** The phone number is in the
  rider payload because a delivery cannot be completed without it. Nothing else from the
  customer row is exposed.
- **No admin rider management.** Deactivating a rider is a database change for now.

## Verification

- `apps/api/app/tests/domain/test_rider_rules.py` covers the rules directly.
- `apps/api/app/tests/test_rider_api.py` drives every route over HTTP against an in-memory
  repository, including the refused cases and the isolation cases.
- `scripts/probe_rider_flow.py` walks the whole chain against the hosted database with the
  API running in development mode: registers a throwaway rider, tries the refused
  assignment, assigns with a reason, the rider reports the four statuses, and the probe
  checks the assignment closed and the rider is free again. It deletes what it created.
  Setup goes through the GoTrue admin API because `profiles.id` references `auth.users`.

# Database migrations

Version controlled SQL migrations for the Wami AI Postgres database (Supabase).

## Naming

`NNNN_short_description.sql`, zero padded and strictly increasing:

- `0001_initial_schema.sql`
- `0002_rls_policies.sql`
- `0003_...`

Never edit a migration that has been applied to a shared environment. Add a new one.

## Source of truth

- Table, column, enum and constraint definitions: `Docs/SPECIFICATION_RECONCILIATION.md`
  section 4 (17 tables) and section 3 (reconciled enums).
- Security policies: `technical-architecture.md` section 10 (RLS must be enabled on every
  table exposed through client access, and is not a substitute for backend authorisation).

## Status

- `0001_initial_schema.sql` creates the 17 tables, the reconciled enums, indexes, the
  `updated_at` triggers, the immutability guards, and enables RLS on every table.
- `0002_delivery_reference_sequence.sql` adds the readable delivery reference sequence.
- `0003_rls_policies.sql` (T-006) adds the tenant isolation and role authorisation
  policies. Clients (`authenticated`) get SELECT on their own tenant's rows and UPDATE on
  their own profile, vendor or rider row and own notifications. No client INSERT or
  DELETE anywhere, and no client write to verification sessions, candidates,
  conversations, messages, AI events, calls, webhooks or audit logs. `anon` gets nothing.
  `app_private` holds the `security definer` ownership helpers those policies call.
- `supabase/seed.sql` is still a placeholder, see ADR-008 D-8.

## Verifying without the Supabase CLI

`scripts/verify_migrations.sh` spins up a throwaway local Postgres cluster, stubs the
Supabase parts (`auth.users`, the `anon`, `authenticated`, `service_role` roles, the default
grants), applies every migration in order, runs `supabase/tests/*.sql`, and applies the seed.

```bash
scripts/verify_migrations.sh
```

It needs Postgres server binaries (`postgresql` package). It is not a substitute for the
Supabase CLI: it does not exercise PostgREST, GoTrue, or hosted role behaviour.

On a machine with the Supabase CLI and Docker, the real check is still:

```bash
supabase start
supabase db reset
supabase status
```

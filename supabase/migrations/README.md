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
- `0002_rls_policies.sql` (T-006) is not written yet. With RLS on and no policies, every
  `anon` and `authenticated` request is denied until those policies land.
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

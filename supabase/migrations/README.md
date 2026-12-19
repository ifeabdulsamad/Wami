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

No schema migration has been written yet. `T-002` establishes the directory, tooling
config and naming convention only. The schema and RLS policies land with the tasks that
own them (`T-006` role guards and policies, `T-009` verification state machine).

Do not hand write a migration that has never been applied. Apply and verify with the
Supabase CLI before opening a pull request:

```bash
supabase start
supabase db reset
supabase status
```

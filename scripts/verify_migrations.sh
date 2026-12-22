#!/usr/bin/env bash
# Verify Supabase migrations against a throwaway local Postgres cluster.
#
# Why this exists: the Supabase CLI needs Docker and a hosted project needs
# credentials. This script proves the SQL applies cleanly and that the important
# constraints actually hold, using only a local Postgres server.
#
# What it stubs: the parts Supabase provides. The `auth` schema with an
# `auth.users` table, and the `anon`, `authenticated`, `service_role` roles.
# Everything in public is the real migration.
#
# Usage: scripts/verify_migrations.sh
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CLUSTER_DIR="${TMPDIR:-/tmp}/wami_pg_verify"
PORT="${WAMI_TEST_PG_PORT:-55432}"
PG_BIN="$(ls -d /usr/lib/postgresql/*/bin 2>/dev/null | sort -V | tail -1 || true)"

if [[ -z "${PG_BIN}" || ! -x "${PG_BIN}/initdb" ]]; then
    echo "Postgres server binaries not found. Install postgresql and retry." >&2
    exit 1
fi

run_pg() {
    if [[ "$(id -u)" -eq 0 ]]; then
        su postgres -c "$1"
    else
        eval "$1"
    fi
}

cleanup() {
    run_pg "${PG_BIN}/pg_ctl -D '${CLUSTER_DIR}' -m immediate stop" >/dev/null 2>&1 || true
    rm -rf "${CLUSTER_DIR}"
}
trap cleanup EXIT

echo "== starting throwaway cluster on port ${PORT}"
rm -rf "${CLUSTER_DIR}"
mkdir -p "${CLUSTER_DIR}"
if [[ "$(id -u)" -eq 0 ]]; then chown postgres "${CLUSTER_DIR}"; fi
run_pg "${PG_BIN}/initdb -D '${CLUSTER_DIR}' -A trust -U postgres --encoding=UTF8" >/dev/null
run_pg "${PG_BIN}/pg_ctl -D '${CLUSTER_DIR}' -o '-p ${PORT} -k /tmp -c listen_addresses=' -l '${CLUSTER_DIR}/server.log' start" >/dev/null

PSQL="${PG_BIN}/psql -h /tmp -p ${PORT} -U postgres -v ON_ERROR_STOP=1 -q"

echo "== creating Supabase shim (auth schema, roles)"
${PSQL} -d postgres <<'SQL'
create schema if not exists auth;
create table if not exists auth.users (
    id uuid primary key,
    email text,
    created_at timestamptz default now()
);
-- Same body Supabase ships: the signed-in user id comes from the request JWT claims,
-- which PostgREST sets per request. Tests set 'request.jwt.claims' themselves.
create or replace function auth.uid()
returns uuid
language sql
stable
as $$
    select coalesce(
        nullif(current_setting('request.jwt.claim.sub', true), ''),
        (nullif(current_setting('request.jwt.claims', true), '')::jsonb ->> 'sub')
    )::uuid;
$$;
do $$
begin
    if not exists (select 1 from pg_roles where rolname = 'anon') then
        create role anon nologin;
    end if;
    if not exists (select 1 from pg_roles where rolname = 'authenticated') then
        create role authenticated nologin;
    end if;
    if not exists (select 1 from pg_roles where rolname = 'service_role') then
        create role service_role nologin bypassrls;
    end if;
end
$$;
SQL

echo "== applying migrations"
for f in "${REPO_ROOT}"/supabase/migrations/*.sql; do
    echo "   $(basename "${f}")"
    ${PSQL} -d postgres -f "${f}" >/dev/null
done

echo "== emulating Supabase default grants for anon and authenticated"
${PSQL} -d postgres <<'SQL'
grant usage on schema public to anon, authenticated;
grant all on all tables in schema public to anon, authenticated;
grant all on all sequences in schema public to anon, authenticated;
SQL

echo "== running schema checks"
for f in "${REPO_ROOT}"/supabase/tests/*.sql; do
    echo "   $(basename "${f}")"
    ${PSQL} -d postgres -f "${f}" >/dev/null
done

echo "== applying seed"
${PSQL} -d postgres -f "${REPO_ROOT}/supabase/seed.sql" >/dev/null

echo "PASS: migrations, schema checks and seed applied cleanly"

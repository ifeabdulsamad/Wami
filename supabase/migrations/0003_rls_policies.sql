-- 0003_rls_policies.sql
--
-- Task T-006: tenant isolation and role authorisation at the database layer.
--
-- 0001 enabled RLS on all 17 tables with no policies, which denies every anon and
-- authenticated request. 0002 took the migration number for the delivery reference
-- sequence, so the policies land here.
--
-- Posture (deliberate, do not widen without a review):
--   * The FastAPI service is the only writer. It authenticates the caller, checks the
--     role, applies the domain rules and talks to Postgres with the service role key.
--   * A signed-in user (role `authenticated`) gets SELECT on the rows their tenant owns
--     and UPDATE on the few rows the user themselves owns (own profile, own vendor or
--     rider row, own notifications).
--   * No client INSERT or DELETE anywhere. No client write to verification_sessions,
--     location_candidates, conversations, messages, ai_events, voice_calls,
--     webhook_events, audit_logs or rider_assignments, because writing them directly
--     would skip the API rules (a client that could update verification_sessions could
--     set customer_confirmed = true and then confirm its own address).
--   * Anonymous (role `anon`, i.e. the publishable key with no user) gets nothing.
--   * The service role bypasses RLS and is unaffected by everything below.
--
-- Tenancy is derived from auth.uid() and the profiles table, never from a JWT claim
-- that the client can edit. profiles.role and profiles.is_active are guarded by a
-- trigger so a signed-in user cannot promote themselves to admin.

-- ---------------------------------------------------------------------------
-- Helpers
--
-- security definer so that a policy can read the ownership chain without recursing
-- through the RLS of the tables it touches. Every helper is stable, pinned to an
-- empty search_path and schema-qualified. They only answer yes or no about the
-- calling user, so they leak nothing on their own.
-- ---------------------------------------------------------------------------

create schema if not exists app_private;

revoke all on schema app_private from public;

create or replace function app_private.current_profile_id()
returns uuid
language sql
stable
security definer
set search_path = ''
as $$
    select auth.uid();
$$;

create or replace function app_private.is_admin()
returns boolean
language sql
stable
security definer
set search_path = ''
as $$
    select exists (
        select 1
        from public.profiles p
        where p.id = auth.uid()
          and p.role = 'admin'
          and p.is_active
    );
$$;

create or replace function app_private.current_vendor_id()
returns uuid
language sql
stable
security definer
set search_path = ''
as $$
    select v.id
    from public.vendors v
    where v.profile_id = auth.uid();
$$;

create or replace function app_private.current_rider_id()
returns uuid
language sql
stable
security definer
set search_path = ''
as $$
    select r.id
    from public.riders r
    where r.profile_id = auth.uid();
$$;

-- Does the calling vendor own this delivery?
create or replace function app_private.vendor_owns_delivery(p_delivery_id uuid)
returns boolean
language sql
stable
security definer
set search_path = ''
as $$
    select exists (
        select 1
        from public.deliveries d
        join public.vendors v on v.id = d.vendor_id
        where d.id = p_delivery_id
          and v.profile_id = auth.uid()
    );
$$;

-- Is the calling rider the one assigned to this delivery?
create or replace function app_private.rider_has_delivery(p_delivery_id uuid)
returns boolean
language sql
stable
security definer
set search_path = ''
as $$
    select exists (
        select 1
        from public.deliveries d
        join public.riders r on r.id = d.rider_id
        where d.id = p_delivery_id
          and r.profile_id = auth.uid()
    );
$$;

create or replace function app_private.vendor_owns_address(p_address_id uuid)
returns boolean
language sql
stable
security definer
set search_path = ''
as $$
    select exists (
        select 1
        from public.addresses a
        join public.customers c on c.id = a.customer_id
        join public.vendors v on v.id = c.vendor_id
        where a.id = p_address_id
          and v.profile_id = auth.uid()
    );
$$;

create or replace function app_private.vendor_owns_conversation(p_conversation_id uuid)
returns boolean
language sql
stable
security definer
set search_path = ''
as $$
    select exists (
        select 1
        from public.conversations c
        join public.deliveries d on d.id = c.delivery_id
        join public.vendors v on v.id = d.vendor_id
        where c.id = p_conversation_id
          and v.profile_id = auth.uid()
    );
$$;

grant usage on schema app_private to authenticated;
grant execute on all functions in schema app_private to authenticated;

-- ---------------------------------------------------------------------------
-- Privilege guard on profiles
--
-- Without this a signed-in vendor could update their own profiles row to
-- role = 'admin' and then pass app_private.is_admin(). RLS filters rows, not columns.
-- ---------------------------------------------------------------------------

create or replace function profiles_guard_privilege_fields()
returns trigger
language plpgsql
as $$
begin
    if (new.role is distinct from old.role or new.is_active is distinct from old.is_active)
        and current_user not in ('postgres', 'supabase_admin', 'service_role') then
        raise exception 'profiles.role and profiles.is_active can only be changed by the service role';
    end if;
    return new;
end;
$$;

create trigger profiles_guard_privilege_fields
    before update on profiles
    for each row execute function profiles_guard_privilege_fields();

-- ---------------------------------------------------------------------------
-- SELECT policies: a caller sees its own tenant's rows and nothing else
-- ---------------------------------------------------------------------------

-- 1. profiles: own row, or any row for an admin
create policy profiles_select_own on profiles
    for select to authenticated
    using (id = auth.uid() or app_private.is_admin());

-- 2. vendors: own vendor row
create policy vendors_select_own on vendors
    for select to authenticated
    using (profile_id = auth.uid() or app_private.is_admin());

-- 3. riders: own row; any vendor may see the rider roster it assigns from
create policy riders_select_own_or_vendor on riders
    for select to authenticated
    using (
        profile_id = auth.uid()
        or app_private.is_admin()
        or app_private.current_vendor_id() is not null
    );

-- 4. customers: only the vendor that owns the customer
create policy customers_select_own_vendor on customers
    for select to authenticated
    using (vendor_id = app_private.current_vendor_id() or app_private.is_admin());

-- 5. addresses: only through the customer's vendor
create policy addresses_select_own_vendor on addresses
    for select to authenticated
    using (app_private.vendor_owns_address(id) or app_private.is_admin());

-- 6. deliveries: the owning vendor, the assigned rider, or an admin
create policy deliveries_select_own_vendor_or_rider on deliveries
    for select to authenticated
    using (
        app_private.vendor_owns_delivery(id)
        or app_private.rider_has_delivery(id)
        or app_private.is_admin()
    );

-- 7. address_landmarks: through the address
create policy address_landmarks_select_own_vendor on address_landmarks
    for select to authenticated
    using (app_private.vendor_owns_address(address_id) or app_private.is_admin());

-- 8. verification_sessions: read only, for the vendor and the assigned rider
create policy verification_sessions_select_own_tenant on verification_sessions
    for select to authenticated
    using (
        app_private.vendor_owns_delivery(delivery_id)
        or app_private.rider_has_delivery(delivery_id)
        or app_private.is_admin()
    );

-- 9. location_candidates: read only, through the address
create policy location_candidates_select_own_vendor on location_candidates
    for select to authenticated
    using (app_private.vendor_owns_address(address_id) or app_private.is_admin());

-- 10. rider_assignments: the vendor that owns the delivery, the rider concerned, an admin
create policy rider_assignments_select_own_tenant on rider_assignments
    for select to authenticated
    using (
        app_private.vendor_owns_delivery(delivery_id)
        or app_private.rider_has_delivery(delivery_id)
        or app_private.is_admin()
    );

-- 11. conversations: through the delivery's vendor
create policy conversations_select_own_vendor on conversations
    for select to authenticated
    using (app_private.vendor_owns_delivery(delivery_id) or app_private.is_admin());

-- 12. messages: through the conversation
create policy messages_select_own_vendor on messages
    for select to authenticated
    using (app_private.vendor_owns_conversation(conversation_id) or app_private.is_admin());

-- 13. ai_events: admin only. Model prompts and outputs are not a vendor surface.
create policy ai_events_select_admin on ai_events
    for select to authenticated
    using (app_private.is_admin());

-- 14. voice_calls: through the conversation
create policy voice_calls_select_own_vendor on voice_calls
    for select to authenticated
    using (app_private.vendor_owns_conversation(conversation_id) or app_private.is_admin());

-- 15. webhook_events: admin only. Provider payloads are not a client surface.
create policy webhook_events_select_admin on webhook_events
    for select to authenticated
    using (app_private.is_admin());

-- 16. notifications: own notifications
create policy notifications_select_own on notifications
    for select to authenticated
    using (profile_id = auth.uid() or app_private.is_admin());

-- 17. audit_logs: admin only
create policy audit_logs_select_admin on audit_logs
    for select to authenticated
    using (app_private.is_admin());

-- ---------------------------------------------------------------------------
-- UPDATE policies: only rows the signed-in user owns, only for their own record
-- ---------------------------------------------------------------------------

create policy profiles_update_own on profiles
    for update to authenticated
    using (id = auth.uid() or app_private.is_admin())
    with check (id = auth.uid() or app_private.is_admin());

create policy vendors_update_own on vendors
    for update to authenticated
    using (profile_id = auth.uid() or app_private.is_admin())
    with check (profile_id = auth.uid() or app_private.is_admin());

-- A rider may take itself available, busy or offline, and edit its vehicle.
create policy riders_update_own on riders
    for update to authenticated
    using (profile_id = auth.uid() or app_private.is_admin())
    with check (profile_id = auth.uid() or app_private.is_admin());

create policy notifications_update_own on notifications
    for update to authenticated
    using (profile_id = auth.uid())
    with check (profile_id = auth.uid());

-- No INSERT or DELETE policy is defined for any table. With RLS enabled, the absence
-- of a policy is the denial: clients cannot insert or delete through PostgREST.
-- Adding one later is a deliberate decision, not a default.

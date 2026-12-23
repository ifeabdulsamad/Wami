-- 0003_rls_isolation_checks.sql
--
-- Behavioural checks for the T-006 row level security policies. Run by
-- scripts/verify_migrations.sh after the migrations and the 0001 schema checks.
-- Every check raises an exception on failure, so a clean run means the whole file
-- executed without error. The transaction is rolled back at the end.
--
-- The harness simulates PostgREST: `set local role authenticated` plus a
-- 'request.jwt.claims' setting that auth.uid() reads. That is exactly what
-- PostgREST does per request, so these are real RLS checks and not privilege
-- errors (the harness grants table privileges to anon and authenticated).

begin;

-- ---------------------------------------------------------------------------
-- Fixtures: two vendors, two tenants, one rider, one admin
-- ---------------------------------------------------------------------------

insert into auth.users (id, email) values
    ('a0000000-0000-0000-0000-000000000001', 'vendor-a@example.test'),
    ('b0000000-0000-0000-0000-000000000002', 'vendor-b@example.test'),
    ('c0000000-0000-0000-0000-000000000003', 'rider@example.test'),
    ('d0000000-0000-0000-0000-000000000004', 'admin@example.test');

insert into profiles (id, full_name, email, role) values
    ('a0000000-0000-0000-0000-000000000001', 'Vendor A', 'vendor-a@example.test', 'vendor'),
    ('b0000000-0000-0000-0000-000000000002', 'Vendor B', 'vendor-b@example.test', 'vendor'),
    ('c0000000-0000-0000-0000-000000000003', 'Rider One', 'rider@example.test', 'rider'),
    ('d0000000-0000-0000-0000-000000000004', 'Platform Admin', 'admin@example.test', 'admin');

insert into vendors (id, profile_id, business_name) values
    ('a1000000-0000-0000-0000-000000000001', 'a0000000-0000-0000-0000-000000000001', 'Tanke Store A'),
    ('b1000000-0000-0000-0000-000000000002', 'b0000000-0000-0000-0000-000000000002', 'Fate Store B');

insert into riders (id, profile_id, availability_status) values
    ('c1000000-0000-0000-0000-000000000003', 'c0000000-0000-0000-0000-000000000003', 'available');

insert into customers (id, vendor_id, full_name) values
    ('a2000000-0000-0000-0000-000000000001', 'a1000000-0000-0000-0000-000000000001', 'Customer A'),
    ('b2000000-0000-0000-0000-000000000002', 'b1000000-0000-0000-0000-000000000002', 'Customer B');

insert into addresses (id, customer_id, original_description) values
    ('a3000000-0000-0000-0000-000000000001', 'a2000000-0000-0000-0000-000000000001',
     'behind the filling station for Tanke'),
    ('b3000000-0000-0000-0000-000000000002', 'b2000000-0000-0000-0000-000000000002',
     'near the roundabout for Fate');

insert into deliveries (id, reference, vendor_id, customer_id, address_id, rider_id, status) values
    ('a4000000-0000-0000-0000-000000000001', 'RLS-A-0001',
     'a1000000-0000-0000-0000-000000000001', 'a2000000-0000-0000-0000-000000000001',
     'a3000000-0000-0000-0000-000000000001', 'c1000000-0000-0000-0000-000000000003', 'assigned'),
    ('b4000000-0000-0000-0000-000000000002', 'RLS-B-0001',
     'b1000000-0000-0000-0000-000000000002', 'b2000000-0000-0000-0000-000000000002',
     'b3000000-0000-0000-0000-000000000002', null, 'awaiting_address');

insert into verification_sessions (id, delivery_id, address_id, token_hash, token_prefix, expires_at)
values ('a5000000-0000-0000-0000-000000000001', 'a4000000-0000-0000-0000-000000000001',
        'a3000000-0000-0000-0000-000000000001', 'rls-hash-a', 'rls_a', now() + interval '24 hours');

insert into conversations (id, delivery_id, customer_id, verification_session_id) values
    ('a6000000-0000-0000-0000-000000000001', 'a4000000-0000-0000-0000-000000000001',
     'a2000000-0000-0000-0000-000000000001', 'a5000000-0000-0000-0000-000000000001');

insert into messages (id, conversation_id, sender, content) values
    ('a7000000-0000-0000-0000-000000000001', 'a6000000-0000-0000-0000-000000000001',
     'customer', 'my shop dey behind the filling station');

insert into audit_logs (actor_id, actor_role, action, entity_type, entity_id) values
    ('a0000000-0000-0000-0000-000000000001', 'vendor', 'delivery.created', 'delivery',
     'a4000000-0000-0000-0000-000000000001');

insert into notifications (id, profile_id, title, message) values
    ('a8000000-0000-0000-0000-000000000001', 'a0000000-0000-0000-0000-000000000001',
     'New delivery', 'RLS-A-0001 is waiting for a destination'),
    ('b8000000-0000-0000-0000-000000000002', 'b0000000-0000-0000-0000-000000000002',
     'New delivery', 'RLS-B-0001 is waiting for a destination');

-- ---------------------------------------------------------------------------
-- Structure: every table has a policy, no client writes exist
-- ---------------------------------------------------------------------------

do $$
declare
    r record;
    bad_text text;
    bad_tables text[];
begin
    for r in select tablename from pg_tables where schemaname = 'public' loop
        if not exists (
            select 1 from pg_policies
            where schemaname = 'public' and tablename = r.tablename
        ) then
            raise exception 'table % has no RLS policy', r.tablename;
        end if;
    end loop;

    select string_agg(tablename || ':' || cmd, ', ') into bad_text
    from pg_policies
    where schemaname = 'public' and cmd in ('INSERT', 'DELETE', 'ALL');

    if bad_text is not null then
        raise exception 'client INSERT/DELETE policies were not approved: %', bad_text;
    end if;

    select array_agg(distinct tablename order by tablename) into bad_tables
    from pg_policies
    where schemaname = 'public' and cmd = 'UPDATE';

    if bad_tables is distinct from array['notifications', 'profiles', 'riders', 'vendors'] then
        raise exception 'UPDATE policies exist on tables they should not: %', bad_tables;
    end if;
end
$$;

-- ---------------------------------------------------------------------------
-- Vendor B: sees its own tenant only, and cannot write anything
-- ---------------------------------------------------------------------------

set local role authenticated;

do $$
declare
    n int;
    hit uuid;
    affected int;
    blocked boolean;
    state text;
begin
    perform set_config('request.jwt.claims', '{"sub":"b0000000-0000-0000-0000-000000000002"}', true);

    -- Own tenant is visible
    select count(*) into n from customers;
    if n <> 1 then raise exception 'vendor B saw % customers, expected 1', n; end if;

    select id into hit from customers;
    if hit <> 'b2000000-0000-0000-0000-000000000002' then
        raise exception 'vendor B read another tenant''s customer %', hit;
    end if;

    -- Tenant A is invisible on every table
    select count(*) into n from addresses where id = 'a3000000-0000-0000-0000-000000000001';
    if n <> 0 then raise exception 'vendor B read vendor A''s address'; end if;

    select count(*) into n from deliveries where id = 'a4000000-0000-0000-0000-000000000001';
    if n <> 0 then raise exception 'vendor B read vendor A''s delivery'; end if;

    select count(*) into n from verification_sessions;
    if n <> 0 then raise exception 'vendor B read % verification sessions, expected 0', n; end if;

    select count(*) into n from conversations;
    if n <> 0 then raise exception 'vendor B read % conversations, expected 0', n; end if;

    select count(*) into n from messages;
    if n <> 0 then raise exception 'vendor B read % messages, expected 0', n; end if;

    select count(*) into n from audit_logs;
    if n <> 0 then raise exception 'vendor B read % audit rows, expected 0', n; end if;

    select count(*) into n from notifications;
    if n <> 1 then raise exception 'vendor B saw % notifications, expected its own 1', n; end if;

    -- Rider roster is readable for assignment
    select count(*) into n from riders;
    if n <> 1 then raise exception 'vendor B saw % riders, expected the roster of 1', n; end if;

    -- Cross-tenant write is filtered to zero rows
    update customers set full_name = 'hacked' where id = 'a2000000-0000-0000-0000-000000000001';
    get diagnostics affected = row_count;
    if affected <> 0 then raise exception 'vendor B updated vendor A''s customer'; end if;

    update addresses set street = 'hacked' where id = 'a3000000-0000-0000-0000-000000000001';
    get diagnostics affected = row_count;
    if affected <> 0 then raise exception 'vendor B updated vendor A''s address'; end if;

    -- No client INSERT anywhere, including into its own tenant
    blocked := false;
    begin
        insert into customers (vendor_id, full_name)
        values ('b1000000-0000-0000-0000-000000000002', 'Inserted By Client');
    exception when others then
        state := sqlstate;
        blocked := (state = '42501');
    end;
    if not blocked then
        raise exception 'a client was allowed to INSERT a customer (sqlstate %)', state;
    end if;

    -- Own vendor row is updatable
    update vendors set business_name = 'Fate Store B Renamed'
    where id = 'b1000000-0000-0000-0000-000000000002';
    get diagnostics affected = row_count;
    if affected <> 1 then raise exception 'vendor B could not update its own vendor row'; end if;

    -- Own profile fields are updatable
    update profiles set full_name = 'Vendor B Renamed'
    where id = 'b0000000-0000-0000-0000-000000000002';
    get diagnostics affected = row_count;
    if affected <> 1 then raise exception 'vendor B could not update its own profile'; end if;
end
$$;

reset role;

-- ---------------------------------------------------------------------------
-- Privilege escalation: a signed-in user cannot promote themselves to admin
-- ---------------------------------------------------------------------------

set local role authenticated;

do $$
declare
    blocked boolean := false;
    state text;
begin
    perform set_config('request.jwt.claims', '{"sub":"b0000000-0000-0000-0000-000000000002"}', true);

    begin
        update profiles set role = 'admin'
        where id = 'b0000000-0000-0000-0000-000000000002';
    exception when others then
        state := sqlstate;
        blocked := true;
    end;

    if not blocked then
        raise exception 'a vendor promoted itself to admin';
    end if;
    if state <> 'P0001' then
        raise exception 'self-promotion failed for the wrong reason: %', state;
    end if;

    -- Reactivation has the same guard
    blocked := false;
    begin
        update profiles set is_active = false
        where id = 'b0000000-0000-0000-0000-000000000002';
    exception when others then
        blocked := true;
    end;
    if not blocked then
        raise exception 'a user changed its own is_active flag';
    end if;
end
$$;

reset role;

-- ---------------------------------------------------------------------------
-- Vendor A: sees its own tenant, cannot write the evidence tables
-- ---------------------------------------------------------------------------

set local role authenticated;

do $$
declare
    n int;
    affected int;
begin
    perform set_config('request.jwt.claims', '{"sub":"a0000000-0000-0000-0000-000000000001"}', true);

    select count(*) into n from customers;
    if n <> 1 then raise exception 'vendor A saw % customers, expected 1', n; end if;

    select count(*) into n from deliveries;
    if n <> 1 then raise exception 'vendor A saw % deliveries, expected 1', n; end if;

    select count(*) into n from verification_sessions;
    if n <> 1 then raise exception 'vendor A saw % verification sessions, expected 1', n; end if;

    select count(*) into n from messages;
    if n <> 1 then raise exception 'vendor A saw % messages, expected 1', n; end if;

    -- The product rule: a vendor cannot confirm on the customer's behalf
    update verification_sessions set customer_confirmed = true, confirmed_at = now(),
        session_status = 'confirmed'
    where id = 'a5000000-0000-0000-0000-000000000001';
    get diagnostics affected = row_count;
    if affected <> 0 then
        raise exception 'a vendor wrote customer confirmation into a verification session';
    end if;

    -- Nor can it confirm the address
    update addresses set verification_status = 'confirmed',
        latitude = 8.4966, longitude = 4.5421,
        confirmed_place_id = 'place-x', confirmed_provider = 'nominatim'
    where id = 'a3000000-0000-0000-0000-000000000001';
    get diagnostics affected = row_count;
    if affected <> 0 then
        raise exception 'a vendor confirmed an address';
    end if;
end
$$;

reset role;

-- ---------------------------------------------------------------------------
-- Rider: the assigned delivery only
-- ---------------------------------------------------------------------------

set local role authenticated;

do $$
declare
    n int;
    hit uuid;
begin
    perform set_config('request.jwt.claims', '{"sub":"c0000000-0000-0000-0000-000000000003"}', true);

    select count(*) into n from deliveries;
    if n <> 1 then raise exception 'rider saw % deliveries, expected 1 assigned', n; end if;

    select id into hit from deliveries;
    if hit <> 'a4000000-0000-0000-0000-000000000001' then
        raise exception 'rider saw a delivery it is not assigned to: %', hit;
    end if;

    select count(*) into n from customers;
    if n <> 0 then raise exception 'rider read % customers, expected 0', n; end if;

    select count(*) into n from addresses;
    if n <> 0 then raise exception 'rider read % addresses directly, expected 0', n; end if;

    select count(*) into n from riders;
    if n <> 1 then raise exception 'rider saw % rider rows, expected its own 1', n; end if;

    select count(*) into n from audit_logs;
    if n <> 0 then raise exception 'rider read % audit rows, expected 0', n; end if;
end
$$;

reset role;

-- ---------------------------------------------------------------------------
-- Admin: sees both tenants and the audit log
-- ---------------------------------------------------------------------------

set local role authenticated;

do $$
declare
    n int;
begin
    perform set_config('request.jwt.claims', '{"sub":"d0000000-0000-0000-0000-000000000004"}', true);

    select count(*) into n from customers;
    if n <> 2 then raise exception 'admin saw % customers, expected 2', n; end if;

    select count(*) into n from deliveries;
    if n <> 2 then raise exception 'admin saw % deliveries, expected 2', n; end if;

    select count(*) into n from verification_sessions;
    if n <> 1 then raise exception 'admin saw % verification sessions, expected 1', n; end if;

    select count(*) into n from audit_logs;
    if n < 1 then raise exception 'admin saw % audit rows, expected at least 1', n; end if;

    -- Admin still cannot write the evidence tables through a client connection
    update verification_sessions set session_status = 'confirmed',
        customer_confirmed = true, confirmed_at = now()
    where id = 'a5000000-0000-0000-0000-000000000001';
    get diagnostics n = row_count;
    if n <> 0 then
        raise exception 'an admin wrote a customer confirmation through a client connection';
    end if;
end
$$;

reset role;

-- ---------------------------------------------------------------------------
-- Anonymous: nothing at all, on every table
-- ---------------------------------------------------------------------------

set local role anon;

do $$
declare
    r record;
    visible int;
begin
    for r in select tablename from pg_tables where schemaname = 'public' loop
        execute format('select count(*) from public.%I', r.tablename) into visible;
        if visible <> 0 then
            raise exception 'anon saw % rows in %', visible, r.tablename;
        end if;
    end loop;
end
$$;

reset role;

rollback;

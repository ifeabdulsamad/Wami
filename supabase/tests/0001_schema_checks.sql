-- 0001_schema_checks.sql
--
-- Behavioural checks for the initial schema. Run by scripts/verify_migrations.sh.
-- Every check raises an exception on failure, so a clean run means the whole file
-- executed without error. The transaction is rolled back at the end, so no test rows
-- survive.

begin;

-- ---------------------------------------------------------------------------
-- Structure
-- ---------------------------------------------------------------------------

do $$
declare
    table_count int;
    rls_count int;
    labels text[];
begin
    select count(*) into table_count
    from information_schema.tables
    where table_schema = 'public' and table_type = 'BASE TABLE';

    if table_count <> 17 then
        raise exception 'expected 17 public tables, found %', table_count;
    end if;

    select count(*) into rls_count
    from pg_class c
    join pg_namespace n on n.oid = c.relnamespace
    where n.nspname = 'public' and c.relkind = 'r' and c.relrowsecurity;

    if rls_count <> 17 then
        raise exception 'expected RLS enabled on 17 tables, found %', rls_count;
    end if;

    select array_agg(e.enumlabel order by e.enumsortorder) into labels
    from pg_enum e
    join pg_type t on t.oid = e.enumtypid
    where t.typname = 'delivery_status';

    if labels is null or labels <> array['awaiting_address', 'address_confirmed', 'assigned', 'picked_up',
        'in_transit', 'arrived', 'delivered', 'delivery_failed', 'cancelled'] then
        raise exception 'delivery_status enum does not match the reconciled contract: %', labels;
    end if;

    select array_agg(e.enumlabel order by e.enumsortorder) into labels
    from pg_enum e
    join pg_type t on t.oid = e.enumtypid
    where t.typname = 'verification_status';

    if labels is null or labels <> array['pending', 'in_progress', 'candidate_found', 'awaiting_confirmation',
        'confirmed', 'needs_review', 'failed'] then
        raise exception 'verification_status enum does not match the reconciled contract: %', labels;
    end if;
end
$$;

-- ---------------------------------------------------------------------------
-- Fixtures
-- ---------------------------------------------------------------------------

insert into auth.users (id, email)
values ('11111111-1111-1111-1111-111111111111', 'vendor@example.test');

insert into profiles (id, full_name, email, role)
values ('11111111-1111-1111-1111-111111111111', 'Test Vendor', 'vendor@example.test', 'vendor');

insert into vendors (id, profile_id, business_name)
values ('22222222-2222-2222-2222-222222222222',
        '11111111-1111-1111-1111-111111111111', 'Tanke Test Store');

insert into customers (id, vendor_id, full_name)
values ('33333333-3333-3333-3333-333333333333',
        '22222222-2222-2222-2222-222222222222', 'Test Customer');

insert into addresses (id, customer_id, original_description)
values ('44444444-4444-4444-4444-444444444444',
        '33333333-3333-3333-3333-333333333333',
        'my house dey behind the filling station for Tanke');

-- ---------------------------------------------------------------------------
-- original_description is immutable
-- ---------------------------------------------------------------------------

do $$
declare blocked boolean := false;
begin
    begin
        update addresses
        set original_description = 'AI cleaned this up'
        where id = '44444444-4444-4444-4444-444444444444';
    exception when others then
        blocked := true;
    end;

    if not blocked then
        raise exception 'original_description was allowed to change';
    end if;
end
$$;

-- ---------------------------------------------------------------------------
-- Coordinates require confirmation
-- ---------------------------------------------------------------------------

do $$
declare blocked boolean := false;
begin
    begin
        insert into addresses (customer_id, original_description, latitude, longitude)
        values ('33333333-3333-3333-3333-333333333333',
                'somewhere near the junction', 8.4966, 4.5421);
    exception when check_violation then
        blocked := true;
    end;

    if not blocked then
        raise exception 'an unconfirmed address accepted coordinates';
    end if;
end
$$;

-- ---------------------------------------------------------------------------
-- A geocoder or model write cannot confirm an address
-- ---------------------------------------------------------------------------

insert into addresses (id, customer_id, original_description)
values ('99999999-9999-9999-9999-999999999999',
        '33333333-3333-3333-3333-333333333333',
        'address that nobody has confirmed');

do $$
declare blocked boolean := false;
begin
    begin
        update addresses
        set verification_status = 'confirmed',
            latitude = 8.4966,
            longitude = 4.5421,
            source = 'geocoder',
            confirmed_provider = 'nominatim',
            confirmed_place_id = 'geocoder-wrote-this'
        where id = '99999999-9999-9999-9999-999999999999';
    exception when others then
        blocked := true;
    end;

    if not blocked then
        raise exception 'an address was confirmed without any customer verification session';
    end if;
end
$$;

-- ---------------------------------------------------------------------------
-- A confirmed session without evidence still cannot confirm an address
-- ---------------------------------------------------------------------------

insert into deliveries (id, reference, vendor_id, customer_id, address_id)
values ('77777777-7777-7777-7777-777777777777', 'WAMI-2026-00001',
        '22222222-2222-2222-2222-222222222222',
        '33333333-3333-3333-3333-333333333333',
        '44444444-4444-4444-4444-444444444444');

insert into verification_sessions
    (id, delivery_id, address_id, token_hash, token_prefix, session_status,
     customer_confirmed, confirmed_at, expires_at)
values ('aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa',
        '77777777-7777-7777-7777-777777777777',
        '44444444-4444-4444-4444-444444444444',
        'hash-confirm', 'vrf_ab12', 'confirmed', true, now(),
        now() + interval '24 hours');

do $$
declare blocked boolean := false;
begin
    begin
        update addresses
        set verification_status = 'confirmed', latitude = 8.4966, longitude = 4.5421
        where id = '44444444-4444-4444-4444-444444444444';
    exception when check_violation then
        blocked := true;
    end;

    if not blocked then
        raise exception 'an address was confirmed with no place id, candidate or GPS evidence';
    end if;
end
$$;

-- ---------------------------------------------------------------------------
-- A customer confirmed session allows the confirmation
-- ---------------------------------------------------------------------------

update addresses
set verification_status = 'confirmed',
    latitude = 8.4966,
    longitude = 4.5421,
    precision_type = 'neighbourhood',
    source = 'geocoder',
    confirmed_provider = 'nominatim',
    confirmed_place_id = 'test-place-1',
    coords_cached_at = now(),
    coords_expires_at = now() + interval '30 days'
where id = '44444444-4444-4444-4444-444444444444';

do $$
declare blocked boolean := false;
begin
    begin
        update addresses
        set latitude = 8.5000, longitude = 4.5500
        where id = '44444444-4444-4444-4444-444444444444';
    exception when others then
        blocked := true;
    end;

    if not blocked then
        raise exception 'a confirmed address had its coordinates changed in place';
    end if;
end
$$;

-- ---------------------------------------------------------------------------
-- audit_logs is append only
-- ---------------------------------------------------------------------------

insert into audit_logs (actor_id, actor_role, action, entity_type, entity_id)
values ('11111111-1111-1111-1111-111111111111', 'vendor', 'delivery.created', 'deliveries',
        '44444444-4444-4444-4444-444444444444');

do $$
declare blocked boolean := false;
begin
    begin
        update audit_logs set action = 'tampered' where action = 'delivery.created';
    exception when others then
        blocked := true;
    end;

    if not blocked then
        raise exception 'audit_logs allowed an update';
    end if;

    blocked := false;
    begin
        delete from audit_logs where action = 'delivery.created';
    exception when others then
        blocked := true;
    end;

    if not blocked then
        raise exception 'audit_logs allowed a delete';
    end if;
end
$$;

-- ---------------------------------------------------------------------------
-- One active rider assignment per delivery
-- ---------------------------------------------------------------------------

insert into auth.users (id, email)
values ('55555555-5555-5555-5555-555555555555', 'rider@example.test');

insert into profiles (id, full_name, role)
values ('55555555-5555-5555-5555-555555555555', 'Test Rider', 'rider');

insert into riders (id, profile_id, vehicle_type)
values ('66666666-6666-6666-6666-666666666666',
        '55555555-5555-5555-5555-555555555555', 'motorcycle');

insert into rider_assignments (delivery_id, rider_id, assigned_by_profile_id)
values ('77777777-7777-7777-7777-777777777777',
        '66666666-6666-6666-6666-666666666666',
        '11111111-1111-1111-1111-111111111111');

do $$
declare blocked boolean := false;
begin
    begin
        insert into rider_assignments (delivery_id, rider_id, assigned_by_profile_id)
        values ('77777777-7777-7777-7777-777777777777',
                '66666666-6666-6666-6666-666666666666',
                '11111111-1111-1111-1111-111111111111');
    exception when unique_violation then
        blocked := true;
    end;

    if not blocked then
        raise exception 'a delivery accepted two active rider assignments';
    end if;
end
$$;

-- ---------------------------------------------------------------------------
-- verification_sessions never store a raw token twice
-- ---------------------------------------------------------------------------

insert into verification_sessions (delivery_id, address_id, token_hash, token_prefix, expires_at)
values ('77777777-7777-7777-7777-777777777777',
        '44444444-4444-4444-4444-444444444444',
        'hash-one', 'vrf_ab12', now() + interval '24 hours');

do $$
declare blocked boolean := false;
begin
    begin
        insert into verification_sessions (delivery_id, address_id, token_hash, token_prefix, expires_at)
        values ('77777777-7777-7777-7777-777777777777',
                '44444444-4444-4444-4444-444444444444',
                'hash-one', 'vrf_cd34', now() + interval '24 hours');
    exception when unique_violation then
        blocked := true;
    end;

    if not blocked then
        raise exception 'duplicate token_hash was accepted';
    end if;
end
$$;

-- ---------------------------------------------------------------------------
-- Confirmation requires a timestamp, and the inverse
-- ---------------------------------------------------------------------------

do $$
declare blocked boolean := false;
begin
    begin
        insert into verification_sessions
            (delivery_id, address_id, token_hash, token_prefix, expires_at, customer_confirmed)
        values ('77777777-7777-7777-7777-777777777777',
                '44444444-4444-4444-4444-444444444444',
                'hash-two', 'vrf_ef56', now() + interval '24 hours', true);
    exception when check_violation then
        blocked := true;
    end;

    if not blocked then
        raise exception 'a session was confirmed without confirmed_at';
    end if;
end
$$;

-- ---------------------------------------------------------------------------
-- Row Level Security denies a client role while no policies exist
--
-- The harness grants table privileges to anon and authenticated the way Supabase
-- does, so this is a real RLS check and not a privilege error. If RLS were off, anon
-- would see the rows inserted above.
-- ---------------------------------------------------------------------------

set local role anon;

do $$
declare visible int;
begin
    select count(*) into visible from profiles;
    if visible <> 0 then
        raise exception 'anon saw % profile rows with RLS enabled and no policies', visible;
    end if;

    select count(*) into visible from audit_logs;
    if visible <> 0 then
        raise exception 'anon saw % audit rows with RLS enabled and no policies', visible;
    end if;
end
$$;

reset role;

rollback;

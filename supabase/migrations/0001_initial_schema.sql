-- 0001_initial_schema.sql
--
-- Wami AI initial schema.
-- Source of truth: Docs/SPECIFICATION_RECONCILIATION.md sections 3 and 4.
-- 17 tables, reconciled enums, foreign keys, indexes, updated_at triggers,
-- immutability guards, and Row Level Security enabled on every table.
--
-- Not in this migration: RLS policies (0002_rls_policies.sql, task T-006).
-- Until those policies exist every table denies client access by default, which is
-- the safe direction to fail. The FastAPI service uses the service role key.
--
-- Rules encoded here on purpose (do not remove):
--   * addresses.original_description is NOT NULL and can never be updated.
--   * addresses.latitude/longitude stay NULL until the address is confirmed, and a
--     confirmed address must name its evidence (confirmed_place_id, confirmed_candidate_id,
--     or customer_gps coordinates).
--   * an address cannot become 'confirmed' unless a verification session for that
--     address is itself confirmed by the customer. A geocoder write or a model write
--     cannot satisfy that, whatever the caller claims.
--   * a confirmed address is frozen: coordinates, place id, candidate, precision, source
--     and status cannot be edited in place.
--   * verification_sessions stores only token_hash and token_prefix, never the raw token.
--   * audit_logs is append only.

-- gen_random_uuid() is built into PostgreSQL 13 and later, so no extension is needed.

-- ---------------------------------------------------------------------------
-- Enumerations (reconciled)
-- ---------------------------------------------------------------------------

create type user_role as enum ('vendor', 'rider', 'admin');

create type supported_language as enum ('en', 'yo', 'pcm', 'ha');

create type verification_status as enum (
    'pending',
    'in_progress',
    'candidate_found',
    'awaiting_confirmation',
    'confirmed',
    'needs_review',
    'failed'
);

create type session_status as enum (
    'pending',
    'collecting_information',
    'awaiting_gps',
    'awaiting_confirmation',
    'confirmed',
    'rejected',
    'expired',
    'escalated',
    'failed'
);

create type delivery_status as enum (
    'awaiting_address',
    'address_confirmed',
    'assigned',
    'picked_up',
    'in_transit',
    'arrived',
    'delivered',
    'delivery_failed',
    'cancelled'
);

create type conversation_state as enum (
    'INITIALIZED',
    'GREETING',
    'LANGUAGE_SELECTION',
    'COLLECTING_ADDRESS',
    'EXTRACTING',
    'NEEDS_CLARIFICATION',
    'SEARCHING_LOCATION',
    'AWAITING_GPS',
    'AWAITING_CONFIRMATION',
    'VERIFIED',
    'ESCALATED',
    'COMPLETED',
    'FAILED'
);

create type conversation_channel as enum ('voice', 'web', 'sms');
create type conversation_status as enum ('active', 'completed', 'failed');
create type message_sender as enum ('customer', 'assistant', 'system');
create type message_input_type as enum ('text', 'speech_transcription', 'dtmf');
create type verification_method as enum ('voice', 'web', 'voice_and_web', 'gps');
create type address_source as enum ('customer_text', 'google_place_id', 'customer_gps', 'geocoder');
create type precision_type as enum ('rooftop', 'street', 'neighbourhood', 'gps', 'unknown');
create type landmark_source as enum ('customer', 'ai');
create type candidate_source_type as enum ('geocoder', 'customer_gps');
create type rider_availability as enum ('available', 'busy', 'offline');
create type assignment_status as enum ('active', 'reassigned', 'unassigned');
create type call_status as enum (
    'initiated',
    'ringing',
    'answered',
    'completed',
    'failed',
    'no_answer',
    'busy',
    'incomplete'
);

-- ---------------------------------------------------------------------------
-- Shared trigger functions
-- ---------------------------------------------------------------------------

create or replace function set_updated_at()
returns trigger
language plpgsql
as $$
begin
    new.updated_at = now();
    return new;
end;
$$;

-- The customer's own words are evidence. They are stored once and never edited.
create or replace function addresses_guard_immutable_fields()
returns trigger
language plpgsql
as $$
begin
    if tg_op = 'INSERT' then
        if new.verification_status = 'confirmed' then
            raise exception
                'an address cannot be inserted as confirmed; confirmation needs a recorded customer session';
        end if;
        return new;
    end if;

    if new.original_description is distinct from old.original_description then
        raise exception 'addresses.original_description is immutable';
    end if;

    if old.verification_status = 'confirmed' then
        if new.latitude is distinct from old.latitude
            or new.longitude is distinct from old.longitude
            or new.confirmed_place_id is distinct from old.confirmed_place_id
            or new.confirmed_provider is distinct from old.confirmed_provider
            or new.confirmed_candidate_id is distinct from old.confirmed_candidate_id
            or new.precision_type is distinct from old.precision_type
            or new.source is distinct from old.source
            or new.verification_status is distinct from old.verification_status then
            raise exception
                'a confirmed address cannot be modified; create a new address row and repoint the delivery';
        end if;
    end if;

    return new;
end;
$$;

-- The central product rule, enforced in the database rather than trusted to callers:
-- an address may only become 'confirmed' when a verification session for that same
-- address has customer_confirmed = true and a confirmed_at timestamp.
create or replace function addresses_require_customer_confirmation()
returns trigger
language plpgsql
as $$
begin
    if new.verification_status = 'confirmed' and old.verification_status <> 'confirmed' then
        if not exists (
            select 1
            from verification_sessions vs
            where vs.address_id = new.id
              and vs.customer_confirmed = true
              and vs.confirmed_at is not null
              and vs.session_status = 'confirmed'
        ) then
            raise exception
                'an address cannot become confirmed without a customer confirmed verification session';
        end if;
    end if;

    return new;
end;
$$;

-- audit_logs is append only. Maintenance needs both a superuser connection and the
-- explicit GUC, so an application role cannot unlock it from inside its own transaction.
create or replace function audit_logs_guard_append_only()
returns trigger
language plpgsql
as $$
begin
    if current_setting('app.allow_audit_mutation', true) = 'on'
        and current_user in ('postgres', 'supabase_admin') then
        if tg_op = 'DELETE' then
            return old;
        end if;
        return new;
    end if;
    raise exception 'audit_logs is append only';
end;
$$;

create or replace function audit_logs_guard_truncate()
returns trigger
language plpgsql
as $$
begin
    if current_setting('app.allow_audit_mutation', true) = 'on'
        and current_user in ('postgres', 'supabase_admin') then
        return null;
    end if;
    raise exception 'audit_logs is append only';
end;
$$;

-- ---------------------------------------------------------------------------
-- 1. profiles
-- ---------------------------------------------------------------------------

create table profiles (
    id uuid primary key references auth.users (id) on delete cascade,
    full_name text not null,
    email text,
    phone_number text,
    role user_role not null default 'vendor',
    preferred_language supported_language not null default 'en',
    avatar_url text,
    is_active boolean not null default true,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

create index profiles_role_idx on profiles (role);

-- ---------------------------------------------------------------------------
-- 2. vendors
-- ---------------------------------------------------------------------------

create table vendors (
    id uuid primary key default gen_random_uuid(),
    profile_id uuid not null unique references profiles (id) on delete cascade,
    business_name text not null,
    business_phone text,
    business_email text,
    business_address text,
    default_language supported_language not null default 'en',
    notification_preferences jsonb not null default '{}'::jsonb,
    is_active boolean not null default true,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

-- ---------------------------------------------------------------------------
-- 3. riders
-- ---------------------------------------------------------------------------

create table riders (
    id uuid primary key default gen_random_uuid(),
    profile_id uuid not null unique references profiles (id) on delete cascade,
    vehicle_type text,
    vehicle_registration text,
    availability_status rider_availability not null default 'offline',
    is_active boolean not null default true,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

-- ---------------------------------------------------------------------------
-- 4. customers (tenant scoped through vendors)
-- ---------------------------------------------------------------------------

create table customers (
    id uuid primary key default gen_random_uuid(),
    vendor_id uuid not null references vendors (id) on delete restrict,
    full_name text not null,
    phone_number text,
    preferred_language supported_language not null default 'en',
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

create index customers_vendor_id_idx on customers (vendor_id);

-- ---------------------------------------------------------------------------
-- 5. addresses
-- ---------------------------------------------------------------------------

create table addresses (
    id uuid primary key default gen_random_uuid(),
    customer_id uuid not null references customers (id) on delete cascade,
    original_description text not null,
    country text not null default 'NG',
    state text,
    city text,
    neighbourhood text,
    street text,
    house_number text,
    formatted_address text,
    latitude double precision,
    longitude double precision,
    precision_type precision_type not null default 'unknown',
    verification_status verification_status not null default 'pending',
    source address_source not null default 'customer_text',
    confirmed_provider text,
    confirmed_place_id text,
    coords_cached_at timestamptz,
    coords_expires_at timestamptz,
    confirmed_candidate_id uuid,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    constraint addresses_original_description_not_blank check (length(btrim(original_description)) > 0),
    constraint addresses_coordinates_paired check (
        (latitude is null and longitude is null)
        or (latitude is not null and longitude is not null)
    ),
    constraint addresses_latitude_range check (latitude is null or (latitude between -90 and 90)),
    constraint addresses_longitude_range check (longitude is null or (longitude between -180 and 180)),
    constraint addresses_coords_require_confirmation check (
        verification_status = 'confirmed' or (latitude is null and longitude is null)
    ),
    constraint addresses_confirmation_has_evidence check (
        verification_status <> 'confirmed'
        or confirmed_candidate_id is not null
        or confirmed_place_id is not null
        or (source = 'customer_gps' and latitude is not null)
    )
);

create index addresses_customer_id_idx on addresses (customer_id);
create index addresses_verification_status_idx on addresses (verification_status);
create index addresses_confirmed_candidate_idx on addresses (confirmed_candidate_id);

-- ---------------------------------------------------------------------------
-- 6. deliveries
-- ---------------------------------------------------------------------------

create table deliveries (
    id uuid primary key default gen_random_uuid(),
    reference text not null unique,
    order_reference text,
    vendor_id uuid not null references vendors (id) on delete restrict,
    customer_id uuid not null references customers (id) on delete restrict,
    address_id uuid not null references addresses (id) on delete restrict,
    rider_id uuid references riders (id) on delete set null,
    status delivery_status not null default 'awaiting_address',
    delivery_notes text,
    completed_at timestamptz,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

create index deliveries_vendor_id_idx on deliveries (vendor_id);
create index deliveries_customer_id_idx on deliveries (customer_id);
create index deliveries_rider_id_idx on deliveries (rider_id);
create index deliveries_status_idx on deliveries (status);
create index deliveries_vendor_status_created_idx on deliveries (vendor_id, status, created_at desc);

-- ---------------------------------------------------------------------------
-- 7. address_landmarks
-- ---------------------------------------------------------------------------

create table address_landmarks (
    id uuid primary key default gen_random_uuid(),
    address_id uuid not null references addresses (id) on delete cascade,
    landmark_name text not null,
    landmark_type text,
    relationship text,
    source landmark_source not null default 'customer',
    confidence numeric(4, 3),
    created_at timestamptz not null default now(),
    constraint address_landmarks_confidence_range check (
        confidence is null or (confidence >= 0 and confidence <= 1)
    )
);

create index address_landmarks_address_id_idx on address_landmarks (address_id);

-- ---------------------------------------------------------------------------
-- 8. verification_sessions
-- ---------------------------------------------------------------------------

create table verification_sessions (
    id uuid primary key default gen_random_uuid(),
    delivery_id uuid not null references deliveries (id) on delete cascade,
    address_id uuid not null references addresses (id) on delete cascade,
    session_status session_status not null default 'pending',
    verification_method verification_method not null default 'web',
    token_hash text not null unique,
    token_prefix text not null,
    customer_confirmed boolean not null default false,
    confirmed_by_channel text,
    confirmed_at timestamptz,
    expires_at timestamptz not null,
    revoked_at timestamptz,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    constraint verification_sessions_confirmation_consistent check (
        (customer_confirmed = false and confirmed_at is null)
        or (customer_confirmed = true and confirmed_at is not null)
    )
);

create index verification_sessions_delivery_id_idx on verification_sessions (delivery_id);
create index verification_sessions_address_id_idx on verification_sessions (address_id);
create index verification_sessions_session_status_idx on verification_sessions (session_status);
create index verification_sessions_delivery_created_idx
    on verification_sessions (delivery_id, created_at desc);

-- ---------------------------------------------------------------------------
-- 9. location_candidates
-- ---------------------------------------------------------------------------

create table location_candidates (
    id uuid primary key default gen_random_uuid(),
    address_id uuid not null references addresses (id) on delete cascade,
    verification_session_id uuid references verification_sessions (id) on delete set null,
    provider text not null,
    provider_place_id text,
    formatted_address text,
    area_name text,
    latitude double precision,
    longitude double precision,
    source_type candidate_source_type not null default 'geocoder',
    coords_expires_at timestamptz,
    match_score numeric,
    selected_by_customer boolean not null default false,
    metadata jsonb not null default '{}'::jsonb,
    created_at timestamptz not null default now(),
    constraint location_candidates_coordinates_paired check (
        (latitude is null and longitude is null)
        or (latitude is not null and longitude is not null)
    )
);

create index location_candidates_address_id_idx on location_candidates (address_id);
create index location_candidates_session_idx on location_candidates (verification_session_id);
create index location_candidates_place_idx on location_candidates (provider, provider_place_id);

-- A confirmed address points at the candidate the customer confirmed.
alter table addresses
    add constraint addresses_confirmed_candidate_fk
    foreign key (confirmed_candidate_id) references location_candidates (id) on delete set null;

-- ---------------------------------------------------------------------------
-- 10. rider_assignments
-- ---------------------------------------------------------------------------

create table rider_assignments (
    id uuid primary key default gen_random_uuid(),
    delivery_id uuid not null references deliveries (id) on delete cascade,
    rider_id uuid not null references riders (id) on delete restrict,
    assigned_by_profile_id uuid not null references profiles (id) on delete restrict,
    status assignment_status not null default 'active',
    notes text,
    assigned_at timestamptz not null default now(),
    ended_at timestamptz
);

create index rider_assignments_delivery_id_idx on rider_assignments (delivery_id);
create index rider_assignments_rider_id_idx on rider_assignments (rider_id);
-- A delivery can have only one active assignment at a time.
create unique index rider_assignments_one_active_per_delivery
    on rider_assignments (delivery_id) where status = 'active';

-- ---------------------------------------------------------------------------
-- 11. conversations
-- ---------------------------------------------------------------------------

create table conversations (
    id uuid primary key default gen_random_uuid(),
    delivery_id uuid not null references deliveries (id) on delete cascade,
    customer_id uuid not null references customers (id) on delete cascade,
    verification_session_id uuid references verification_sessions (id) on delete set null,
    channel conversation_channel not null default 'web',
    language supported_language not null default 'en',
    current_state conversation_state not null default 'INITIALIZED',
    status conversation_status not null default 'active',
    started_at timestamptz not null default now(),
    ended_at timestamptz,
    created_at timestamptz not null default now()
);

create index conversations_delivery_id_idx on conversations (delivery_id);
create index conversations_session_idx on conversations (verification_session_id);

-- ---------------------------------------------------------------------------
-- 12. messages
-- ---------------------------------------------------------------------------

create table messages (
    id uuid primary key default gen_random_uuid(),
    conversation_id uuid not null references conversations (id) on delete cascade,
    sender message_sender not null,
    content text not null,
    language supported_language,
    input_type message_input_type not null default 'text',
    created_at timestamptz not null default now()
);

create index messages_conversation_id_idx on messages (conversation_id);
create index messages_conversation_created_idx on messages (conversation_id, created_at);

-- ---------------------------------------------------------------------------
-- 13. ai_events
-- ---------------------------------------------------------------------------

create table ai_events (
    id uuid primary key default gen_random_uuid(),
    conversation_id uuid not null references conversations (id) on delete cascade,
    event_type text not null,
    provider text,
    model text,
    input_summary jsonb,
    output_data jsonb,
    latency_ms integer,
    token_usage jsonb,
    success boolean not null default true,
    error_code text,
    created_at timestamptz not null default now()
);

create index ai_events_conversation_id_idx on ai_events (conversation_id);

-- ---------------------------------------------------------------------------
-- 14. voice_calls
-- ---------------------------------------------------------------------------

create table voice_calls (
    id uuid primary key default gen_random_uuid(),
    conversation_id uuid not null references conversations (id) on delete cascade,
    verification_session_id uuid references verification_sessions (id) on delete set null,
    provider text not null,
    provider_call_id text unique,
    phone_number text,
    call_status call_status not null default 'initiated',
    failure_reason text,
    duration_seconds integer,
    idempotency_key text unique,
    started_at timestamptz,
    ended_at timestamptz,
    created_at timestamptz not null default now()
);

create index voice_calls_conversation_id_idx on voice_calls (conversation_id);

-- ---------------------------------------------------------------------------
-- 15. webhook_events
-- ---------------------------------------------------------------------------

create table webhook_events (
    id uuid primary key default gen_random_uuid(),
    provider text not null,
    provider_event_id text not null,
    event_type text,
    signature_valid boolean not null,
    payload_summary jsonb,
    processed_at timestamptz,
    created_at timestamptz not null default now(),
    constraint webhook_events_provider_event_unique unique (provider, provider_event_id)
);

-- ---------------------------------------------------------------------------
-- 16. notifications
-- ---------------------------------------------------------------------------

create table notifications (
    id uuid primary key default gen_random_uuid(),
    profile_id uuid not null references profiles (id) on delete cascade,
    delivery_id uuid references deliveries (id) on delete cascade,
    title text not null,
    message text not null,
    notification_type text,
    is_read boolean not null default false,
    created_at timestamptz not null default now()
);

create index notifications_profile_id_idx on notifications (profile_id);
create index notifications_profile_unread_idx on notifications (profile_id) where is_read = false;

-- ---------------------------------------------------------------------------
-- 17. audit_logs
-- ---------------------------------------------------------------------------

create table audit_logs (
    id uuid primary key default gen_random_uuid(),
    actor_id uuid,
    actor_role text,
    action text not null,
    entity_type text not null,
    entity_id uuid not null,
    metadata jsonb not null default '{}'::jsonb,
    created_at timestamptz not null default now()
);

create index audit_logs_entity_idx on audit_logs (entity_type, entity_id);
create index audit_logs_actor_idx on audit_logs (actor_id);
create index audit_logs_created_idx on audit_logs (created_at desc);

-- ---------------------------------------------------------------------------
-- Triggers
-- ---------------------------------------------------------------------------

create trigger profiles_set_updated_at
    before update on profiles
    for each row execute function set_updated_at();

create trigger vendors_set_updated_at
    before update on vendors
    for each row execute function set_updated_at();

create trigger riders_set_updated_at
    before update on riders
    for each row execute function set_updated_at();

create trigger customers_set_updated_at
    before update on customers
    for each row execute function set_updated_at();

create trigger addresses_set_updated_at
    before update on addresses
    for each row execute function set_updated_at();

create trigger addresses_guard_immutable_fields
    before update on addresses
    for each row execute function addresses_guard_immutable_fields();

create trigger addresses_require_customer_confirmation
    before update on addresses
    for each row execute function addresses_require_customer_confirmation();

create trigger deliveries_set_updated_at
    before update on deliveries
    for each row execute function set_updated_at();

create trigger verification_sessions_set_updated_at
    before update on verification_sessions
    for each row execute function set_updated_at();

create trigger audit_logs_guard_append_only
    before update or delete on audit_logs
    for each row execute function audit_logs_guard_append_only();

create trigger audit_logs_guard_truncate
    before truncate on audit_logs
    for each statement execute function audit_logs_guard_truncate();

-- ---------------------------------------------------------------------------
-- Row Level Security: enabled on every table. Policies land in 0002.
-- With RLS on and no policies, every anon and authenticated request is denied.
-- ---------------------------------------------------------------------------

alter table profiles enable row level security;
alter table vendors enable row level security;
alter table riders enable row level security;
alter table customers enable row level security;
alter table addresses enable row level security;
alter table deliveries enable row level security;
alter table address_landmarks enable row level security;
alter table verification_sessions enable row level security;
alter table location_candidates enable row level security;
alter table rider_assignments enable row level security;
alter table conversations enable row level security;
alter table messages enable row level security;
alter table ai_events enable row level security;
alter table voice_calls enable row level security;
alter table webhook_events enable row level security;
alter table notifications enable row level security;
alter table audit_logs enable row level security;

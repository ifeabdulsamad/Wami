-- Wámi AI synthetic demo seed data (ADR-008 D-8).
--
-- All names, emails, phone numbers, and order references are synthetic (@example.test,
-- +2348000000xxx) and safe for local/staging demos and CI (`scripts/verify_migrations.sh`).
-- Idempotent: safe to re-run with `ON CONFLICT DO NOTHING`.

begin;

-- 1. Synthetic auth.users rows (required by profiles.id -> auth.users.id)
insert into auth.users (id, email)
values
    ('a0000000-0000-0000-0000-000000000001', 'vendor.demo@example.test'),
    ('a0000000-0000-0000-0000-000000000002', 'rider1.demo@example.test'),
    ('a0000000-0000-0000-0000-000000000003', 'rider2.demo@example.test'),
    ('a0000000-0000-0000-0000-000000000004', 'admin.demo@example.test')
on conflict (id) do nothing;

-- 2. Profiles (1 vendor, 2 riders, 1 platform admin)
insert into profiles (id, full_name, email, phone_number, role, preferred_language)
values
    ('a0000000-0000-0000-0000-000000000001', 'Amina Lawal (Demo)', 'vendor.demo@example.test', '+2348000000001', 'vendor', 'en'),
    ('a0000000-0000-0000-0000-000000000002', 'Musa Ibrahim (Demo)', 'rider1.demo@example.test', '+2348000000002', 'rider', 'ha'),
    ('a0000000-0000-0000-0000-000000000003', 'Tunde Bakare (Demo)', 'rider2.demo@example.test', '+2348000000003', 'rider', 'yo'),
    ('a0000000-0000-0000-0000-000000000004', 'Wami Admin (Demo)', 'admin.demo@example.test', '+2348000000004', 'admin', 'en')
on conflict (id) do nothing;

-- 3. Vendor in Tanke, Ilorin
insert into vendors (
    id, profile_id, business_name, business_phone, business_email, business_address, default_language
)
values (
    'b0000000-0000-0000-0000-000000000001',
    'a0000000-0000-0000-0000-000000000001',
    'Tanke Fresh Mart (Demo)',
    '+2348000000001',
    'orders.demo@example.test',
    'Tanke Junction, Ilorin, Kwara',
    'en'
)
on conflict (id) do nothing;

-- 4. Two synthetic riders
insert into riders (id, profile_id, vehicle_type, vehicle_registration, availability_status)
values
    ('c0000000-0000-0000-0000-000000000001', 'a0000000-0000-0000-0000-000000000002', 'Motorcycle', 'KWL-001-DM', 'available'),
    ('c0000000-0000-0000-0000-000000000002', 'a0000000-0000-0000-0000-000000000003', 'Motorcycle', 'KWL-002-DM', 'busy')
on conflict (id) do nothing;

-- 5. Three synthetic customers
insert into customers (id, vendor_id, full_name, phone_number, preferred_language)
values
    ('d0000000-0000-0000-0000-000000000001', 'b0000000-0000-0000-0000-000000000001', 'Kemi Adeyemi (Demo)', '+2348000000101', 'pcm'),
    ('d0000000-0000-0000-0000-000000000002', 'b0000000-0000-0000-0000-000000000001', 'Sadiq Umar (Demo)', '+2348000000102', 'ha'),
    ('d0000000-0000-0000-0000-000000000003', 'b0000000-0000-0000-0000-000000000001', 'Folake Ojo (Demo)', '+2348000000103', 'yo')
on conflict (id) do nothing;

-- 6. Five synthetic addresses across Ilorin landmarks (Tanke, Oja Oba, Challenge, Fate, Unity Road)
insert into addresses (
    id, customer_id, original_description, city, state, neighbourhood,
    formatted_address, latitude, longitude, precision_type, verification_status, source
)
values
    (
        'e0000000-0000-0000-0000-000000000001',
        'd0000000-0000-0000-0000-000000000001',
        'I dey Tanke, near the big filling station opposite pharmacy',
        'Ilorin', 'Kwara', 'Tanke',
        null, null, null, 'unknown', 'pending', 'customer_text'
    ),
    (
        'e0000000-0000-0000-0000-000000000002',
        'd0000000-0000-0000-0000-000000000002',
        'Wajen Oja Oba, kusa da babban masallaci',
        'Ilorin', 'Kwara', 'Oja Oba',
        null, null, null, 'unknown', 'in_progress', 'customer_text'
    ),
    (
        'e0000000-0000-0000-0000-000000000003',
        'd0000000-0000-0000-0000-000000000003',
        'Lẹhin Challenge bookshop, ile alawọ ewe',
        'Ilorin', 'Kwara', 'Challenge',
        'Challenge Area, Ilorin', 8.4812, 4.5536, 'gps', 'confirmed', 'customer_gps'
    ),
    (
        'e0000000-0000-0000-0000-000000000004',
        'd0000000-0000-0000-0000-000000000001',
        'Near Fate roundabout, beside the yellow plaza',
        'Ilorin', 'Kwara', 'Fate',
        'Fate Roundabout, Ilorin', 8.4910, 4.5810, 'street', 'confirmed', 'customer_gps'
    ),
    (
        'e0000000-0000-0000-0000-000000000005',
        'd0000000-0000-0000-0000-000000000002',
        'Unity Road, opposite the bank junction',
        'Ilorin', 'Kwara', 'Unity Road',
        null, null, null, 'unknown', 'needs_review', 'customer_text'
    )
on conflict (id) do nothing;

-- 7. Five synthetic deliveries
insert into deliveries (
    id, reference, order_reference, vendor_id, customer_id, address_id, rider_id, status, delivery_notes
)
values
    (
        'f0000000-0000-0000-0000-000000000001',
        'WAMI-DEMO-00001', 'DEMO-101',
        'b0000000-0000-0000-0000-000000000001',
        'd0000000-0000-0000-0000-000000000001',
        'e0000000-0000-0000-0000-000000000001',
        null, 'awaiting_address', 'Call customer at gate'
    ),
    (
        'f0000000-0000-0000-0000-000000000002',
        'WAMI-DEMO-00002', 'DEMO-102',
        'b0000000-0000-0000-0000-000000000001',
        'd0000000-0000-0000-0000-000000000002',
        'e0000000-0000-0000-0000-000000000002',
        null, 'awaiting_address', 'Fragile groceries'
    ),
    (
        'f0000000-0000-0000-0000-000000000003',
        'WAMI-DEMO-00003', 'DEMO-103',
        'b0000000-0000-0000-0000-000000000001',
        'd0000000-0000-0000-0000-000000000003',
        'e0000000-0000-0000-0000-000000000003',
        null, 'address_confirmed', 'Confirmed GPS pin at Challenge'
    ),
    (
        'f0000000-0000-0000-0000-000000000004',
        'WAMI-DEMO-00004', 'DEMO-104',
        'b0000000-0000-0000-0000-000000000001',
        'd0000000-0000-0000-0000-000000000001',
        'e0000000-0000-0000-0000-000000000004',
        'c0000000-0000-0000-0000-000000000002', 'assigned', 'Assigned to Tunde Bakare'
    ),
    (
        'f0000000-0000-0000-0000-000000000005',
        'WAMI-DEMO-00005', 'DEMO-105',
        'b0000000-0000-0000-0000-000000000001',
        'd0000000-0000-0000-0000-000000000002',
        'e0000000-0000-0000-0000-000000000005',
        null, 'awaiting_address', 'Needs vendor follow-up'
    )
on conflict (id) do nothing;

-- 8. Active rider assignment for WAMI-DEMO-00004
insert into rider_assignments (id, delivery_id, rider_id, assigned_by_profile_id, status, notes)
values (
    '90000000-0000-0000-0000-000000000001',
    'f0000000-0000-0000-0000-000000000004',
    'c0000000-0000-0000-0000-000000000002',
    'a0000000-0000-0000-0000-000000000001',
    'active',
    'Deliver before 4pm'
)
on conflict (id) do nothing;

commit;

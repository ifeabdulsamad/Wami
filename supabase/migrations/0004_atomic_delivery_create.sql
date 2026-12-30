-- 0004_atomic_delivery_create.sql
--
-- Creating a delivery inserts a customer, an initial address, and the delivery row.
-- Doing those three inserts as separate PostgREST calls leaves orphaned customer/address
-- rows if a later insert fails. This RPC wraps all three in one Postgres transaction.

create or replace function public.create_delivery_bundle(
    p_vendor_id uuid,
    p_customer_full_name text,
    p_customer_phone_number text default null,
    p_customer_preferred_language text default 'en',
    p_original_description text default '',
    p_order_reference text default null,
    p_delivery_notes text default null
)
returns jsonb
language plpgsql
security invoker
set search_path = ''
as $$
declare
    v_customer_id uuid;
    v_address_id uuid;
    v_delivery public.deliveries%rowtype;
begin
    insert into public.customers (
        vendor_id,
        full_name,
        phone_number,
        preferred_language
    )
    values (
        p_vendor_id,
        p_customer_full_name,
        nullif(btrim(coalesce(p_customer_phone_number, '')), ''),
        p_customer_preferred_language::public.language_code
    )
    returning id into v_customer_id;

    insert into public.addresses (
        customer_id,
        original_description
    )
    values (
        v_customer_id,
        p_original_description
    )
    returning id into v_address_id;

    insert into public.deliveries (
        vendor_id,
        customer_id,
        address_id,
        order_reference,
        delivery_notes
    )
    values (
        p_vendor_id,
        v_customer_id,
        v_address_id,
        nullif(btrim(coalesce(p_order_reference, '')), ''),
        nullif(btrim(coalesce(p_delivery_notes, '')), '')
    )
    returning * into v_delivery;

    return jsonb_build_object(
        'id', v_delivery.id,
        'reference', v_delivery.reference,
        'status', v_delivery.status::text,
        'customer_id', v_customer_id,
        'address_id', v_address_id,
        'created_at', v_delivery.created_at
    );
end;
$$;

revoke all on function public.create_delivery_bundle(
    uuid, text, text, text, text, text, text
) from public, anon, authenticated;

grant execute on function public.create_delivery_bundle(
    uuid, text, text, text, text, text, text
) to service_role;

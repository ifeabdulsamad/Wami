-- 0002_delivery_reference_sequence.sql
--
-- Deliveries need a human readable reference of the form WAMI-2026-00001. Generating
-- it in application code means a race between two requests that both read the same
-- maximum, so the sequence lives in the database and the default does the work.
--
-- Split out of the planned RLS policy migration so this schema change stays small and
-- reviewable. RLS policies move to 0003.

create sequence if not exists delivery_reference_seq;

alter table deliveries
    alter column reference set default (
        'WAMI-'
        || to_char(now() at time zone 'utc', 'YYYY')
        || '-'
        || lpad(nextval('delivery_reference_seq')::text, 5, '0')
    );

-- Restart numbering cleanly if the sequence is behind existing rows (safe to re-run).
do $$
declare
    highest text;
    next_number bigint;
begin
    select max(reference) into highest
    from deliveries
    where reference ~ '^WAMI-[0-9]{4}-[0-9]{5}$';

    if highest is not null then
        next_number := substring(highest from 11)::bigint + 1;
        if next_number > (select last_value from delivery_reference_seq) then
            perform setval('delivery_reference_seq', next_number, false);
        end if;
    end if;
end
$$;

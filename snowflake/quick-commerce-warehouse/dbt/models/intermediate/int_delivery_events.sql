{{ config(unique_key='event_id') }}

-- One row per delivery event. The same record can arrive again in a later file.
select *
from {{ ref('stg_delivery_events') }}
{% if is_incremental() %}
where _loaded_at >= {{ reload_from() }}
{% endif %}
qualify row_number() over (partition by event_id order by _loaded_at desc) = 1

{{ config(unique_key='order_id') }}

-- One row per order. The same record can arrive again in a later file.
select *
from {{ ref('stg_orders') }}
{% if is_incremental() %}
where _loaded_at >= {{ reload_from() }}
{% endif %}
qualify row_number() over (partition by order_id order by _loaded_at desc) = 1

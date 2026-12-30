{{ config(unique_key=['order_id', 'line_number']) }}

-- One row per order line. The same record can arrive again in a later file.
select *
from {{ ref('stg_order_items') }}
{% if is_incremental() %}
where _loaded_at >= {{ reload_from() }}
{% endif %}
qualify row_number() over (partition by order_id, line_number order by _loaded_at desc) = 1

{{ config(unique_key='payment_id') }}

-- One row per payment. The same record can arrive again in a later file.
select *
from {{ ref('stg_payments') }}
{% if is_incremental() %}
where _loaded_at >= {{ reload_from() }}
{% endif %}
qualify row_number() over (partition by payment_id order by _loaded_at desc) = 1

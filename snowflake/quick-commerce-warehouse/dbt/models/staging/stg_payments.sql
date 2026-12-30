select
    {{ json_field('payload', 'payment_id', 'varchar') }} as payment_id,
    {{ json_field('payload', 'order_id', 'varchar') }} as order_id,
    upper(trim({{ json_field('payload', 'payment_method', 'varchar') }})) as payment_method,
    {{ json_field('payload', 'amount', 'bigint') }} as amount,
    {{ json_field('payload', 'status', 'varchar') }} as payment_status,
    _loaded_at
from {{ source('raw', 'payments') }}

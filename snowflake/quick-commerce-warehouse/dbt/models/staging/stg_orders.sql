select
    order_id,
    coalesce(nullif(trim(customer_id), ''), 'UNKNOWN') as customer_id,
    store_id,
    ordered_at,
    promised_minutes,
    subtotal,
    discount,
    delivery_fee,
    _loaded_at
from {{ source('raw', 'orders') }}

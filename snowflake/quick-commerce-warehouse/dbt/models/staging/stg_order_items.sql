select
    order_id,
    line_number,
    product_id,
    quantity,
    unit_price,
    _loaded_at
from {{ source('raw', 'order_items') }}

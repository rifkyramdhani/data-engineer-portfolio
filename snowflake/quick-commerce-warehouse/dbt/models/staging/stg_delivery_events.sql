select
    {{ json_field('payload', 'event_id', 'varchar') }} as event_id,
    {{ json_field('payload', 'order_id', 'varchar') }} as order_id,
    {{ json_field('payload', 'status', 'varchar') }} as status,
    {{ json_field('payload', 'event_time', timestamp_with_zone()) }} as event_time,
    _loaded_at
from {{ source('raw', 'delivery_events') }}

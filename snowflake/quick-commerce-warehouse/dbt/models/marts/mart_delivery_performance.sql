select
    store_id,
    store_name,
    sum(delivered_orders) as total_orders,
    sum(late_orders) as late_orders,
    sum(delivery_seconds) as total_delivery_seconds,
    round(100.0 * sum(late_orders) / sum(delivered_orders), 1) as late_order_pct,
    round(sum(delivery_seconds) / 60.0 / sum(delivered_orders), 1) as avg_delivery_minutes
from {{ ref('mart_store_daily') }}
group by store_id, store_name
having sum(delivered_orders) > 0

select
    store_id,
    store_name,
    sum(delivered_orders) as total_orders,
    sum(revenue) as total_revenue
from {{ ref('mart_store_daily') }}
group by store_id, store_name
having sum(delivered_orders) > 0

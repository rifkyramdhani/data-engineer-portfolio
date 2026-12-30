-- One row per store and day. The single place where delivered revenue and lateness are defined.
select
    orders.order_date,
    orders.store_id,
    stores.store_name,
    stores.city,
    count(*) as placed_orders,
    sum(case when orders.order_status = 'DELIVERED' then 1 else 0 end) as delivered_orders,
    sum(case when orders.order_status = 'DELIVERED' then orders.net_revenue else 0 end) as revenue,
    sum(case when orders.order_status = 'DELIVERED' and orders.is_late then 1 else 0 end) as late_orders,
    sum(case when orders.order_status = 'DELIVERED' then orders.delivery_seconds else 0 end) as delivery_seconds
from {{ ref('fct_orders') }} as orders
inner join {{ ref('dim_store') }} as stores on orders.store_id = stores.store_id
group by orders.order_date, orders.store_id, stores.store_name, stores.city

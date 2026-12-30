{{ config(
    materialized='incremental',
    incremental_strategy='merge',
    unique_key='order_id',
    on_schema_change='fail'
) }}

-- An order changes when its order row, payment or any delivery event arrives,
-- so a late event updates an order from an earlier day.
with
{% if is_incremental() %}
changed_orders as (
    select order_id from {{ ref('int_orders') }} where _loaded_at >= {{ reload_from() }}
    union
    select order_id from {{ ref('int_payments') }} where _loaded_at >= {{ reload_from() }}
    union
    select order_id from {{ ref('int_delivery_events') }} where _loaded_at >= {{ reload_from() }}
),
{% endif %}

orders as (
    select * from {{ ref('int_orders') }}
    {% if is_incremental() %}
    where order_id in (select order_id from changed_orders)
    {% endif %}
),

payments as (
    select * from {{ ref('int_payments') }}
    {% if is_incremental() %}
    where order_id in (select order_id from changed_orders)
    {% endif %}
),

deliveries as (
    select
        order_id,
        min(case when status = 'DELIVERED' then event_time end) as delivered_at,
        min(case when status = 'CANCELLED' then event_time end) as cancelled_at,
        max(_loaded_at) as _loaded_at
    from {{ ref('int_delivery_events') }}
    {% if is_incremental() %}
    where order_id in (select order_id from changed_orders)
    {% endif %}
    group by order_id
),

joined as (
    select
        orders.order_id,
        orders.customer_id,
        orders.store_id,
        orders.ordered_at,
        cast(orders.ordered_at as date) as order_date,
        extract(hour from orders.ordered_at) as order_hour,
        orders.promised_minutes,
        orders.subtotal,
        orders.discount,
        orders.subtotal - orders.discount as net_revenue,
        orders.delivery_fee,
        payments.payment_method,
        payments.payment_status,
        case
            when deliveries.delivered_at is not null then 'DELIVERED'
            when deliveries.cancelled_at is not null then 'CANCELLED'
            else 'IN_PROGRESS'
        end as order_status,
        deliveries.delivered_at,
        {{ dbt.datediff('orders.ordered_at', 'deliveries.delivered_at', 'second') }} as delivery_seconds,
        greatest(
            orders._loaded_at,
            coalesce(payments._loaded_at, orders._loaded_at),
            coalesce(deliveries._loaded_at, orders._loaded_at)
        ) as _loaded_at
    from orders
    left join payments on orders.order_id = payments.order_id
    left join deliveries on orders.order_id = deliveries.order_id
)

select
    *,
    delivery_seconds > promised_minutes * 60 as is_late
from joined

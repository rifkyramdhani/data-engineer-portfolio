select orders.order_id, orders.subtotal, sum(items.gross_sales) as item_total
from {{ ref('fct_orders') }} as orders
left join {{ ref('fct_order_items') }} as items on orders.order_id = items.order_id
group by orders.order_id, orders.subtotal
having orders.subtotal <> coalesce(sum(items.gross_sales), 0)

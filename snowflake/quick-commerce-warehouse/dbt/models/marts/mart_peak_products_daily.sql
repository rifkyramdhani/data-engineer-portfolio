-- Delivered orders placed from 18:00 to 21:59, per day, city and product
select
    orders.order_date,
    stores.city,
    items.product_id,
    products.product_name,
    products.category,
    sum(items.quantity) as units_sold,
    sum(items.gross_sales) as gross_sales
from {{ ref('fct_order_items') }} as items
inner join {{ ref('fct_orders') }} as orders on items.order_id = orders.order_id
inner join {{ ref('dim_store') }} as stores on orders.store_id = stores.store_id
inner join {{ ref('dim_product_history') }} as products
    on items.product_id = products.product_id and products.is_current
where orders.order_status = 'DELIVERED'
    and orders.order_hour between 18 and 21
group by orders.order_date, stores.city, items.product_id, products.product_name, products.category

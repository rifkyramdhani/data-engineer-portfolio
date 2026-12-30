-- Every item must have been sold at the price that was valid on the order date
select items.order_id, items.line_number, items.unit_price, products.price
from {{ ref('fct_order_items') }} as items
inner join {{ ref('fct_orders') }} as orders on items.order_id = orders.order_id
left join {{ ref('dim_product_history') }} as products
    on items.product_id = products.product_id
    and orders.order_date >= products.valid_from
    and (orders.order_date < products.valid_to or products.valid_to is null)
where products.price is null or items.unit_price <> products.price

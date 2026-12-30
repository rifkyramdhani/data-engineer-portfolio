{{ config(materialized='view') }}

select
    order_id,
    line_number,
    product_id,
    quantity,
    unit_price,
    quantity * unit_price as gross_sales
from {{ ref('int_order_items') }}

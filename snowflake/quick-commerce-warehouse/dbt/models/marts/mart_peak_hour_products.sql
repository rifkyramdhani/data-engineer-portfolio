select
    product_id,
    product_name,
    category,
    sum(units_sold) as units_sold,
    sum(gross_sales) as gross_sales
from {{ ref('mart_peak_products_daily') }}
group by product_id, product_name, category

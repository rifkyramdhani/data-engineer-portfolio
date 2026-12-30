-- Rows found on only one side are differences from the generator's correct answer
with actual as (select product_id, product_name, category, units_sold, gross_sales from {{ ref('mart_peak_hour_products') }}),
expected as (select product_id, product_name, category, units_sold, gross_sales from {{ source('raw', 'expected_peak_hour_products') }})
(select 'only in model' as side, * from actual except select 'only in model', * from expected)
union all
(select 'only in expected' as side, * from expected except select 'only in expected', * from actual)

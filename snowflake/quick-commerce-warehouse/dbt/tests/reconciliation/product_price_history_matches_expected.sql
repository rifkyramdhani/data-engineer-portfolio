-- Rows found on only one side are differences from the generator's correct answer
with actual as (select product_id, price, valid_from, valid_to from {{ ref('dim_product_history') }}),
expected as (select product_id, price, valid_from, valid_to from {{ source('raw', 'expected_product_price_history') }})
(select 'only in model' as side, * from actual except select 'only in model', * from expected)
union all
(select 'only in expected' as side, * from expected except select 'only in expected', * from actual)

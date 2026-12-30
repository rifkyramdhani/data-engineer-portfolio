-- Rows found on only one side are differences from the generator's correct answer
with actual as (select store_id, store_name, total_orders, total_revenue from {{ ref('mart_revenue_by_store') }}),
expected as (select store_id, store_name, total_orders, total_revenue from {{ source('raw', 'expected_revenue_by_store') }})
(select 'only in model' as side, * from actual except select 'only in model', * from expected)
union all
(select 'only in expected' as side, * from expected except select 'only in expected', * from actual)

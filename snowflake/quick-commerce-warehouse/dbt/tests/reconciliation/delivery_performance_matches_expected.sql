-- Rows found on only one side are differences from the generator's correct answer
with actual as (select store_id, store_name, total_orders, late_orders, total_delivery_seconds from {{ ref('mart_delivery_performance') }}),
expected as (select store_id, store_name, total_orders, late_orders, total_delivery_seconds from {{ source('raw', 'expected_delivery_performance') }})
(select 'only in model' as side, * from actual except select 'only in model', * from expected)
union all
(select 'only in expected' as side, * from expected except select 'only in expected', * from actual)

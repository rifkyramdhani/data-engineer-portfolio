-- Slowly changing dimension (type 2) built from daily snapshots:
-- keep only the days on which something changed, then close each version at the next one.
with compared as (
    select
        *,
        lag(product_name) over (partition by product_id order by snapshot_date) as previous_name,
        lag(category) over (partition by product_id order by snapshot_date) as previous_category,
        lag(price) over (partition by product_id order by snapshot_date) as previous_price
    from {{ ref('stg_product_snapshots') }}
),

versions as (
    select *
    from compared
    where product_name is distinct from previous_name
        or category is distinct from previous_category
        or price is distinct from previous_price
)

select
    product_id,
    product_name,
    category,
    price,
    snapshot_date as valid_from,
    lead(snapshot_date) over (partition by product_id order by snapshot_date) as valid_to,
    lead(snapshot_date) over (partition by product_id order by snapshot_date) is null as is_current
from versions

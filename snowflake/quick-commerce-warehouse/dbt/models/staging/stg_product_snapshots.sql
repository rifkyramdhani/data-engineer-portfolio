select
    product_id,
    product_name,
    category,
    price,
    cast(split_part(split_part(_file_name, 'snapshot_date=', 2), '/', 1) as date) as snapshot_date
from {{ source('raw', 'products') }}

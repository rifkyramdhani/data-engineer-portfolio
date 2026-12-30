select store_id, store_name, city, area
from {{ source('raw', 'stores') }}

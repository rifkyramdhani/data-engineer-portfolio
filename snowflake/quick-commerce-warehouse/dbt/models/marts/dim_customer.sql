-- Email is left out on purpose: no report needs it.
select customer_id, customer_name, signup_date
from {{ source('raw', 'customers') }}

union all

select 'UNKNOWN', 'Unknown customer', cast(null as date)

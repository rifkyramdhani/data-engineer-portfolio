-- Hide customer emails from every role except the loader. Needs Enterprise Edition.
use role accountadmin;
use schema quick_commerce.raw;

create masking policy if not exists mask_email as (value varchar) returns varchar ->
  case when current_role() = 'QC_LOADER' then value
       else regexp_replace(value, '^[^@]+', '*****') end;

alter table customers modify column email set masking policy mask_email;

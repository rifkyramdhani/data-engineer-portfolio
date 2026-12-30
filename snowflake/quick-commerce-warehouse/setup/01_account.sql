-- Roles, warehouses, cost limits and grants. Run once in Snowsight as ACCOUNTADMIN.
use role accountadmin;

-- Cost control: small warehouses that stop after 60 idle seconds, under one credit limit
create resource monitor if not exists qc_monthly
  with credit_quota = 20 frequency = monthly start_timestamp = immediately
  triggers on 75 percent do notify
           on 95 percent do suspend
           on 100 percent do suspend_immediate;

create warehouse if not exists qc_load_wh
  warehouse_size = xsmall auto_suspend = 60 auto_resume = true initially_suspended = true;
create warehouse if not exists qc_transform_wh
  warehouse_size = xsmall auto_suspend = 60 auto_resume = true initially_suspended = true;
create warehouse if not exists qc_analyst_wh
  warehouse_size = xsmall auto_suspend = 60 auto_resume = true initially_suspended = true
  statement_timeout_in_seconds = 300;

alter warehouse qc_load_wh set resource_monitor = qc_monthly;
alter warehouse qc_transform_wh set resource_monitor = qc_monthly;
alter warehouse qc_analyst_wh set resource_monitor = qc_monthly;

-- One role per job, each with only the access it needs
create role if not exists qc_loader;
create role if not exists qc_transformer;
create role if not exists qc_analyst;
grant role qc_loader to role sysadmin;
grant role qc_transformer to role sysadmin;
grant role qc_analyst to role sysadmin;

set me = current_user();
grant role qc_loader to user identifier($me);
grant role qc_transformer to user identifier($me);
grant role qc_analyst to user identifier($me);

grant usage on warehouse qc_load_wh to role qc_loader;
grant usage on warehouse qc_transform_wh to role qc_transformer;
grant usage on warehouse qc_analyst_wh to role qc_analyst;
grant usage on warehouse qc_analyst_wh to role qc_transformer;  -- owner of the dashboard

create database if not exists quick_commerce;
create schema if not exists quick_commerce.raw;
create schema if not exists quick_commerce.ops;
create schema if not exists quick_commerce.analytics_marts;

grant usage on database quick_commerce to role qc_loader;
grant usage, create schema on database quick_commerce to role qc_transformer;
grant usage on database quick_commerce to role qc_analyst;

-- Loader writes raw. Transformer only reads raw. Analyst only sees the marts.
grant usage, create table, create stage, create file format on schema quick_commerce.raw to role qc_loader;
grant usage on schema quick_commerce.raw to role qc_transformer;
grant select on future tables in schema quick_commerce.raw to role qc_transformer;

grant ownership on schema quick_commerce.ops to role qc_transformer copy current grants;
grant ownership on schema quick_commerce.analytics_marts to role qc_transformer copy current grants;
grant usage on schema quick_commerce.analytics_marts to role qc_analyst;
grant select on future tables in schema quick_commerce.analytics_marts to role qc_analyst;
grant select on future views in schema quick_commerce.analytics_marts to role qc_analyst;

grant execute task on account to role qc_transformer;

-- Landing stage and raw tables. Run once.
use role qc_loader;
use warehouse qc_load_wh;
use schema quick_commerce.raw;

create file format if not exists csv_format
  type = csv skip_header = 1 field_optionally_enclosed_by = '"' empty_field_as_null = true;
create file format if not exists json_format type = json;
create stage if not exists landing;

create table if not exists stores (
  store_id varchar, store_name varchar, city varchar, area varchar,
  _file_name varchar, _loaded_at timestamp_ltz);

create table if not exists customers (
  customer_id varchar, customer_name varchar, email varchar, signup_date date,
  _file_name varchar, _loaded_at timestamp_ltz);

create table if not exists products (
  product_id varchar, product_name varchar, category varchar, price number(12, 0),
  _file_name varchar, _loaded_at timestamp_ltz);

create table if not exists orders (
  order_id varchar, customer_id varchar, store_id varchar, ordered_at timestamp_tz,
  promised_minutes number(5, 0), subtotal number(12, 0), discount number(12, 0), delivery_fee number(12, 0),
  _file_name varchar, _loaded_at timestamp_ltz);

create table if not exists order_items (
  order_id varchar, line_number number(5, 0), product_id varchar, quantity number(8, 0), unit_price number(12, 0),
  _file_name varchar, _loaded_at timestamp_ltz);

-- JSON stays in one VARIANT column, so new source fields do not break the load
create table if not exists payments (payload variant, _file_name varchar, _loaded_at timestamp_ltz);
create table if not exists delivery_events (payload variant, _file_name varchar, _loaded_at timestamp_ltz)
  change_tracking = true;

-- Correct answers from the generator, used only by the reconciliation tests
create table if not exists expected_revenue_by_store (
  store_id varchar, store_name varchar, total_orders number, total_revenue number);
create table if not exists expected_delivery_performance (
  store_id varchar, store_name varchar, total_orders number, late_orders number, total_delivery_seconds number);
create table if not exists expected_peak_hour_products (
  product_id varchar, product_name varchar, category varchar, units_sold number, gross_sales number);
create table if not exists expected_product_price_history (
  product_id varchar, price number(12, 0), valid_from date, valid_to date);

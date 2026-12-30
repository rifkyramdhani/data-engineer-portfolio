-- Load every staged file that has not been loaded yet. Safe to run again:
-- COPY INTO remembers loaded files for 64 days and skips them.
use role qc_loader;
use warehouse qc_load_wh;
use schema quick_commerce.raw;

copy into stores from (
  select $1, $2, $3, $4, metadata$filename, metadata$start_scan_time from @landing/raw/stores/)
  file_format = (format_name = csv_format);

copy into customers from (
  select $1, $2, $3, $4, metadata$filename, metadata$start_scan_time from @landing/raw/customers/)
  file_format = (format_name = csv_format);

copy into products from (
  select $1, $2, $3, $4, metadata$filename, metadata$start_scan_time from @landing/raw/products/)
  file_format = (format_name = csv_format);

copy into orders from (
  select $1, $2, $3, $4, $5, $6, $7, $8, metadata$filename, metadata$start_scan_time from @landing/raw/orders/)
  file_format = (format_name = csv_format);

copy into order_items from (
  select $1, $2, $3, $4, $5, metadata$filename, metadata$start_scan_time from @landing/raw/order_items/)
  file_format = (format_name = csv_format);

copy into payments from (
  select $1, metadata$filename, metadata$start_scan_time from @landing/raw/payments/)
  file_format = (format_name = json_format);

copy into delivery_events from (
  select $1, metadata$filename, metadata$start_scan_time from @landing/raw/delivery_events/)
  file_format = (format_name = json_format);

copy into expected_revenue_by_store from @landing/expected/revenue_by_store/
  file_format = (format_name = csv_format);
copy into expected_delivery_performance from @landing/expected/delivery_performance/
  file_format = (format_name = csv_format);
copy into expected_peak_hour_products from @landing/expected/peak_hour_products/
  file_format = (format_name = csv_format);
copy into expected_product_price_history from @landing/expected/product_price_history/
  file_format = (format_name = csv_format);

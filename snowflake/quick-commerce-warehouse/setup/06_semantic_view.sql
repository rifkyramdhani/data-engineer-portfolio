-- Business definitions in one place, for Cortex Analyst and for SQL users.
-- Run after the first dbt build.
use role qc_transformer;
use warehouse qc_transform_wh;
use schema quick_commerce.analytics_marts;

create or replace semantic view store_operations
  tables (
    orders as quick_commerce.analytics_marts.fct_orders
      primary key (order_id)
      with synonyms = ('pesanan', 'transactions')
      comment = 'One row per order',
    stores as quick_commerce.analytics_marts.dim_store
      primary key (store_id)
      with synonyms = ('dark stores', 'toko')
      comment = 'One row per dark store'
  )
  relationships (
    orders_to_stores as orders (store_id) references stores
  )
  facts (
    orders.delivered_revenue as case when order_status = 'DELIVERED' then net_revenue end,
    orders.delivered_flag as case when order_status = 'DELIVERED' then 1 else 0 end,
    orders.late_pct as case when order_status = 'DELIVERED' then iff(is_late, 100, 0) end,
    orders.delivery_minutes as delivery_seconds / 60
  )
  dimensions (
    orders.order_date as order_date comment = 'Date the order was placed, WIB',
    orders.order_hour as order_hour comment = 'Hour the order was placed, 0 to 23, WIB',
    orders.order_status as order_status comment = 'DELIVERED, CANCELLED or IN_PROGRESS',
    orders.payment_method as payment_method with synonyms = ('metode pembayaran'),
    stores.store_name as store_name with synonyms = ('nama toko'),
    stores.city as city with synonyms = ('kota')
  )
  metrics (
    orders.total_revenue as sum(orders.delivered_revenue)
      with synonyms = ('sales', 'omzet', 'pendapatan')
      comment = 'Rupiah, delivered orders after discount, without delivery fee',
    orders.delivered_orders as sum(orders.delivered_flag)
      comment = 'Number of delivered orders',
    orders.late_order_pct as avg(orders.late_pct)
      with synonyms = ('late rate', 'persentase terlambat')
      comment = 'Share of delivered orders that took longer than promised',
    orders.avg_delivery_minutes as avg(orders.delivery_minutes)
      comment = 'Average minutes from order to delivery'
  )
  comment = 'Revenue and delivery performance of the dark stores';

grant select on semantic view store_operations to role qc_analyst;

-- Must return the same revenue as mart_revenue_by_store
select * from semantic_view(
  store_operations
  dimensions stores.store_name
  metrics orders.total_revenue, orders.late_order_pct
) order by total_revenue desc;

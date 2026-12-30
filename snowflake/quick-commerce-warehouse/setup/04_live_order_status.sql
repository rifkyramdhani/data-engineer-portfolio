-- Near-real-time order status with a stream and a task, separate from the dbt batch.
-- The task is created suspended. Resume it for a demo, then suspend it to save credits.
use role qc_transformer;
use warehouse qc_transform_wh;
use schema quick_commerce.ops;

create table if not exists live_order_status (
  order_id varchar, store_id varchar, status varchar, status_rank number, status_at timestamp_tz);

create stream if not exists delivery_events_stream
  on table quick_commerce.raw.delivery_events append_only = true show_initial_rows = true;

create task if not exists refresh_live_order_status
  warehouse = qc_transform_wh
  schedule = '5 minute'
  when system$stream_has_data('quick_commerce.ops.delivery_events_stream')
as
merge into live_order_status as target
using (
  select
    payload:order_id::varchar as order_id,
    payload:store_id::varchar as store_id,
    payload:status::varchar as status,
    decode(payload:status::varchar, 'PLACED', 1, 'PACKED', 2, 'PICKED_UP', 3, 'DELIVERED', 4, 'CANCELLED', 4) as status_rank,
    payload:event_time::timestamp_tz as status_at
  from delivery_events_stream
  qualify row_number() over (partition by order_id order by status_rank desc, status_at desc) = 1
) as source
on target.order_id = source.order_id
-- A late event must not move an order backwards
when matched and source.status_rank > target.status_rank then update set
  status = source.status, status_rank = source.status_rank, status_at = source.status_at
when not matched then insert (order_id, store_id, status, status_rank, status_at)
  values (source.order_id, source.store_id, source.status, source.status_rank, source.status_at);

-- alter task refresh_live_order_status resume;
-- alter task refresh_live_order_status suspend;

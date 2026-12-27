# Quick-Commerce Data Generator

Generates synthetic data for an Indonesian quick-commerce company: 12 dark stores in 7 cities, 40 products, and deliveries promised within 10 to 20 minutes. All names and figures are made up.

It is the shared source for the Snowflake, Databricks and AWS projects in this repository. The Microsoft Fabric project uses its own, earlier dataset.

## Run

Python 3.9 or later, no packages to install:

```bash
python3 generate.py
```

The default is 92 days (October to December 2025, including the 10.10, 11.11 and 12.12 campaigns) and about 315,000 orders. It writes roughly 310 MB to `output/`, which is not committed. The same options and seed always produce the same files.

For a small sample:

```bash
python3 generate.py --days 7 --orders-per-day 200 --customers 500
```

Each run replaces the previous contents of the output folder. Other options: `--out`, `--start`, `--seed`.

## Raw files

| Path in `output/raw/` | Format | One row per |
|---|---|---|
| `stores.csv` | CSV | store |
| `customers.csv` | CSV | customer |
| `products/snapshot_date=*/` | CSV | product per day, with that day's price |
| `orders/load_date=*/` | CSV | order |
| `order_items/load_date=*/` | CSV | product in an order |
| `payments/load_date=*/` | JSON Lines | payment |
| `delivery_events/ingest_date=*/` | JSON Lines | delivery status change |

Amounts are whole rupiah. Timestamps are WIB (`+07:00`). Orders carry no status: whether an order was delivered or cancelled comes from its delivery events.

## Deliberate quality problems

| Problem | How to handle it |
|---|---|
| Duplicate orders, some in the next day's file | Deduplicate on `order_id` across files |
| Duplicate events | Deduplicate on `event_id` |
| Events arriving 1 to 3 days late | Use `event_time`, and reprocess earlier days |
| Inconsistent `payment_method` case and spaces | Trim and uppercase |
| Empty `customer_id` | Keep the order and map it to an unknown customer |

`output/manifest.json` records how many of each were added.

Late and re-sent records can create a few partitions after the last order date.

## Expected answers

`output/expected/` holds the correct results for a pipeline to match:

| File | Definition |
|---|---|
| `revenue_by_store.csv` | Delivered orders; revenue is `subtotal - discount`, without delivery fee |
| `delivery_performance.csv` | Delivered orders; late means delivery took longer than `promised_minutes` |
| `peak_hour_products.csv` | Delivered orders placed from 18:00 to 21:59; sales before discount |
| `product_price_history.csv` | Price versions (SCD2); `valid_to` is exclusive and empty for the current price |

## Test

```bash
python3 -m unittest discover -s tests
```

The tests clean the raw files separately from the generator and check that the results equal the expected answers.

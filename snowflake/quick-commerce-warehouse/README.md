# Quick-Commerce Warehouse: Snowflake, dbt and Airflow

A daily batch pipeline for an Indonesian quick-commerce company. Airflow runs it, Snowflake stores the data, and dbt builds the reports. It handles duplicates and late events, keeps price history, and proves its results against known correct answers.

The data is synthetic and comes from the [data generator](../../data-generator/README.md). The problems solved here are cases 1 to 15 in [the case list](../../docs/data-engineering-cases.md).

> **Status:** run on Snowflake (AWS Jakarta) on 27 December 2026. The same models and tests also run on DuckDB, so CI needs no Snowflake account.

![Store operations dashboard](screenshots/10-dashboard.png)

## Architecture

```mermaid
flowchart LR
    files[Daily CSV and JSON files] -->|PUT| stage[Internal stage]
    stage -->|COPY INTO| raw[RAW tables]
    raw --> stg[Staging views<br>clean and rename]
    stg --> int[Intermediate<br>incremental, deduplicated]
    int --> marts[Marts<br>facts, dimensions, reports]
    marts --> dash[Streamlit dashboard]
    marts --> sem[Semantic view]
    sem --> chat[Cortex Analyst chat]
    raw -->|stream and task| live[OPS live order status]
    airflow[Airflow, daily] -.->|loads| stage
    airflow -.->|runs dbt| stg
```

| Folder | Contents |
|---|---|
| `setup/` | Roles, warehouses, raw tables, `COPY INTO`, stream and task, masking, semantic view |
| `scripts/` | Loaders for Snowflake and DuckDB, and the local test |
| `dbt/` | Models and data tests |
| `airflow/` | Daily DAG, run locally in Docker with the Astro CLI |
| `dashboard/` | Streamlit app: store dashboard and a chat page on the semantic view |
| `screenshots/` | The project running on Snowflake and Airflow |

## Results

| Check | Result |
|---|---|
| Data loaded | 315,031 orders, 1,013,166 order lines and 1,234,938 delivery events after deduplication |
| Incremental build | 39 of 39 dbt steps passed, including all four comparisons with the expected answers |
| Loading the same files again | 0 rows added |
| Stream and task | Live status matches the batch: 302,438 delivered and 12,593 cancelled |
| Access | The analyst role reads the marts but not raw or staging; the transformer role sees `*****@example.com` |
| Chat | "Toko mana yang paling sering terlambat?" returns Kemang Express at 29.0%, the same as the expected answer |
| Airflow, one day | 35 of 35 tasks passed in 51 seconds |
| Airflow, backfill of three days | 3 of 3 runs passed |
| Airflow, reloading a loaded day | Row counts unchanged |
| Airflow, a day without files | Stopped at `check_files`, nothing loaded, alert logged |
| One store's revenue changed by Rp1 | Reconciliation failed; it passed again once restored |

## Walkthrough

**1. Separate warehouses for loading, transforming and analysis**, each extra small and suspended when idle.

![Warehouses](screenshots/01-warehouses.png)

**2. Raw tables**, owned by the loader role.

![Raw schema](screenshots/02-raw-schema.png)

**3. Daily files loaded with `COPY INTO`.** Each file is loaded once.

![Copy history](screenshots/03-copy-history.png)

**4. Lineage of `fct_orders`**, from the deduplicated tables to the marts and semantic view.

![Lineage](screenshots/04-lineage.png)

**5. The marts.**

![Marts schema](screenshots/05-marts-schema.png)

**6. Price history (SCD type 2).** Every price has the dates on which it was valid.

![Price history](screenshots/06-price-history.png)

**7. Masked emails**, hidden even from an administrator.

![Masked emails](screenshots/07-masked-emails.png)

**8. Live order status**, refreshed by a task when the stream has new events.

![Task run](screenshots/08-live-status-task.png)

**9. Semantic view**, with one definition for each metric.

![Semantic view](screenshots/09-semantic-view.png)

**10. Chat with the data.** Cortex Analyst turns the question into SQL using those definitions.

![Cortex Analyst chat](screenshots/11-cortex-analyst-chat.png)

**11. Daily runs with Airflow.** Each run checks the files, loads one day, builds every dbt model as its own task, and compares the results with the expected answers.

![Airflow DAG](screenshots/12-airflow-dag.png)

**12. Backfill and a failed run.** Three days were rebuilt with a backfill. The red run had no files for its day, so it stopped before loading anything.

![Airflow runs](screenshots/13-airflow-runs.png)

## Design decisions

- **An order is rebuilt when any part of it changes.** `fct_orders` picks up orders whose order row, payment or delivery event is new. A delivery confirmed three days late therefore corrects the original day.
- **Incremental runs re-read 60 minutes.** Records that were still loading during the previous run are not missed, and `merge` makes re-reading harmless.
- **Price history is built from daily snapshots with SQL** instead of `dbt snapshot`, so it can be rebuilt in full from raw data at any time.
- **Orders without a customer are kept** and linked to an "Unknown customer" row, so revenue stays complete.
- **The marts contain no email address.** Masking protects the raw table as a second layer.

For the daily runs:

- **A run replaces its own day.** The day's rows are deleted and reloaded in one transaction, so retries and backfills never create duplicates.
- **Missing files stop the run before anything is loaded.** Reports then stay at the last good day instead of showing a partial one.
- **Every dbt model is its own Airflow task**, created by Cosmos. A failure shows which model broke, and only that part needs a retry.
- **Connection problems are retried, wrong numbers are not.** Loads and models retry twice. Reconciliation fails at once.
- **One run at a time**, because two runs must not merge into the same incremental tables.

## Test locally, no account needed

Use Python 3.11 or 3.12. From this folder:

```bash
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python ../../data-generator/generate.py
bash scripts/test_local.sh 2025-12-28
```

The script loads data up to 28 December and builds everything. It then loads the remaining days, runs the incremental build, and compares the results with the expected answers.

To open the dashboard on the local data, install Streamlit in a separate environment, because its dependencies can conflict with dbt:

```bash
python3.11 -m venv .venv-dashboard
.venv-dashboard/bin/pip install -r dashboard/requirements-local.txt
.venv-dashboard/bin/streamlit run dashboard/streamlit_app.py
```

## Run on Snowflake

Masking needs Enterprise Edition. Everything else works on Standard.

1. Create a key pair:

   ```bash
   openssl genrsa 2048 | openssl pkcs8 -topk8 -nocrypt -out ~/.ssh/snowflake_key.p8
   chmod 600 ~/.ssh/snowflake_key.p8
   openssl rsa -in ~/.ssh/snowflake_key.p8 -pubout | grep -v '^-' | tr -d '\n'
   ```

2. In Snowsight, register the public key printed by the last command:

   ```sql
   alter user MY_USER set rsa_public_key = '<public key>';
   ```

3. In Snowsight, run `setup/01_account.sql`, then `setup/02_raw_tables.sql`.

4. Copy `.env.example` to `.env`, fill it in, then load the first days and build:

   ```bash
   source .env
   python scripts/load_snowflake.py --through 2025-12-28
   cd dbt
   export DBT_PROFILES_DIR=.
   dbt build --target snowflake --exclude tag:reconciliation
   ```

5. Load the remaining days and build incrementally, this time with reconciliation:

   ```bash
   python ../scripts/load_snowflake.py
   dbt build --target snowflake --vars '{lookback_minutes: 0}'
   ```

   The variable is only for this demo. With both loads minutes apart, the usual 60-minute lookback would read everything again.

6. In Snowsight, run `setup/04_live_order_status.sql`, `setup/05_masking.sql` and `setup/06_semantic_view.sql`.

7. Create the dashboard, then open it in Snowsight under Projects > Streamlit:

   ```bash
   python ../scripts/deploy_dashboard.py
   ```

## Run daily with Airflow

You need Docker, the Astro CLI, and steps 1 to 5 above. From this folder:

```bash
cd airflow
cp .env.example .env
astro dev start
```

Fill in `.env` before starting. The key is read from `~/.ssh/snowflake_key.p8`. To send failure alerts to Slack, set `ALERT_WEBHOOK_URL`.

Turn on `quick_commerce_daily` in the Airflow UI. It runs at midnight WIB for the day before. The data covers October to December 2025, so scheduled runs stop at `check_files`. Choose the days yourself:

- **One day:** trigger the DAG and fill in `day`, for example `2025-12-12`.
- **Several days:**

  ```bash
  astro dev run backfill create --dag-id quick_commerce_daily --from-date 2025-12-29T00:00:00+07:00 --to-date 2025-12-31T00:00:00+07:00 --reprocess-behavior completed
  ```

Stop Airflow with `astro dev stop`.

## Limits and cleanup

- Files are read from this machine. In production they would arrive in cloud storage.
- If a corrected file no longer contains an order, the raw table drops it but the incremental models keep it. That case needs `dbt build --full-refresh`.

If you regenerate the data with other options, empty the stage and raw tables first. Files with the same name are not uploaded or loaded twice.

To remove everything afterwards, drop the `quick_commerce` database, the three `qc_*` warehouses, the three `qc_*` roles and the `qc_monthly` resource monitor.

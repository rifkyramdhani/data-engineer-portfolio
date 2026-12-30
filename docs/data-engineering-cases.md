# Data Engineering Cases

One quick-commerce company, three separate end-to-end projects. Each case starts from a business problem that exists in the [generated data](../data-generator/README.md) and ends with a check that shows it is solved.

**Status:** ✅ built and run · ⬜ planned

## Shared by every platform

These cases are solved on all three platforms, and the results must equal the same expected answers.

| # | Business problem | Engineering case | Solved when |
|---|---|---|---|
| 1 | Revenue is too high because some orders are sent twice, sometimes a day apart | Deduplication across files | `revenue_by_store` matches |
| 2 | Yesterday's delivery report is wrong because rider phones were offline | Late events, reprocessing earlier days | `delivery_performance` matches |
| 3 | Each evening's purchasing plan needs the top sellers from 18:00 to 22:00 | Joining items, orders and events at the right grain | `peak_hour_products` matches |

## Snowflake and Airflow: a trusted warehouse for finance and operations

Project: [snowflake/quick-commerce-warehouse](../snowflake/quick-commerce-warehouse/README.md)

| # | Business problem | Engineering case | Technique | Status |
|---|---|---|---|---|
| 4 | Reloading everything each night is slow and costly | Incremental loading | dbt `merge` models with a load-time watermark and lookback | ✅ |
| 5 | Finance cannot explain margins because old prices are overwritten | Price history (SCD type 2) | Version rows built from daily snapshots | ✅ |
| 6 | Guest orders disappear from customer reports | Missing dimension keys | "Unknown customer" row | ✅ |
| 7 | Nobody notices bad data until a manager complains | Data quality checks | dbt tests and reconciliation, run in CI | ✅ |
| 8 | A repeated load doubles the data | Safe reruns | `COPY INTO` file tracking | ✅ |
| 9 | Analysts can see customer emails | Access control and masking | Three roles, masking policy, no email in the marts | ✅ |
| 10 | Operations needs order status sooner than the nightly batch | Change data capture | Stream and task | ✅ |
| 11 | A forgotten warehouse uses up the budget | Cost control | Auto-suspend and a resource monitor | ✅ |
| 12 | Store managers wait for someone to send them a report | Self-service reporting | Streamlit dashboard on the marts | ✅ |
| 13 | Teams calculate "revenue" differently | One definition for each metric | Semantic view, with a Cortex Analyst chat page | ✅ |
| 14 | The pipeline depends on someone running scripts in the right order | Scheduled orchestration | Airflow DAG with one task per dbt model | ✅ |
| 15 | An old day has to be corrected without touching the others | Backfill and safe retries | Replace one day in a transaction, Airflow backfill | ✅ |

## Databricks: live delivery tracking

| # | Business problem | Engineering case | Technique | Status |
|---|---|---|---|---|
| 16 | Late orders are only discovered the next day | Streaming with late and duplicate events | Auto Loader, Structured Streaming, watermarks | ⬜ |
| 17 | An app release adds a field and the pipeline stops | Schema evolution and quarantine | Rescued data, separate table for bad records | ⬜ |
| 18 | Dispatchers want a warning before an order is late | Late-delivery risk features | PySpark window functions, feature table | ⬜ |
| 19 | Queries slow down as small streaming files pile up | Table maintenance | `OPTIMIZE`, liquid clustering, before and after timing | ⬜ |
| 20 | Streaming, checks and table maintenance are started by hand | Orchestration on the platform | Databricks Jobs with dependencies, retries and alerts | ⬜ |

## AWS: an automated data lake

| # | Business problem | Engineering case | Technique | Status |
|---|---|---|---|---|
| 21 | Someone starts the pipeline by hand every morning | Event-driven orchestration | S3 events, EventBridge, Step Functions | ⬜ |
| 22 | A failed run is noticed too late and is hard to repeat | Retries, alerts, backfill by date | Step Functions, dead-letter queue, SNS | ⬜ |
| 23 | Queries scan every file and cost too much | Lake table design | Glue, Iceberg partitions, Athena, bytes scanned before and after | ⬜ |
| 24 | Nobody can rebuild the environment | Infrastructure as code | Terraform, least-privilege IAM, budget alert | ⬜ |

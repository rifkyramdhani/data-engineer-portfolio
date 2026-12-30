# Data Engineer Portfolio

Data engineering projects by Rifky Ramdhani.

## Quick-commerce data platform

An Indonesian quick-commerce company promises delivery in 10 to 20 minutes from 12 dark stores. It needs correct revenue, delivery and product figures from data that contains duplicates, late events and changing prices.

Each platform has its own end-to-end project, from raw files to reports, with its own README. They share only the synthetic data and its correct answers, so the results can be compared.

![Store operations dashboard](snowflake/quick-commerce-warehouse/screenshots/10-dashboard.png)

| Project | What it does | Tools | Status |
|---|---|---|---|
| [Data generator](data-generator/README.md) | Creates about 315,000 orders with deliberate quality problems, plus the correct answers | Python | ✅ |
| [Snowflake warehouse](snowflake/quick-commerce-warehouse/README.md) | Daily batch pipeline with price history, masking, backfill, failure alerts, a dashboard and a chat page | Snowflake, dbt, Airflow, Streamlit, Cortex Analyst | ✅ |
| Databricks lakehouse | Live delivery tracking with streaming | Structured Streaming, Delta Lake, Databricks Jobs | Planned |
| AWS data lake | Event-driven pipeline that starts when files arrive | S3, Step Functions, Glue, Iceberg, Terraform | Planned |

The [case list](docs/data-engineering-cases.md) shows the business problem behind each part and how it is solved.

**To try it without a cloud account**, follow [Test locally](snowflake/quick-commerce-warehouse/README.md#test-locally-no-account-needed). It builds the warehouse on DuckDB and compares it with the correct answers.

## Earlier projects

| Project | Tools |
|---|---|
| [E-commerce medallion pipeline](microsoft-fabric/fabric-medallion-ecommerce-pipeline/README.md) | Microsoft Fabric, PySpark, Power BI |
| [CSV to MySQL](airflow-csv-to-mysql/dags) | Airflow, MySQL |
| [Order models](dbt/dbt_project/models) | dbt |

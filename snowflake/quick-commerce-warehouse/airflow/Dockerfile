FROM astrocrpublic.azurecr.io/runtime:3.3-2

# dbt gets its own environment, because its dependencies can conflict with Airflow
RUN python -m venv /usr/local/airflow/dbt_venv && \
    /usr/local/airflow/dbt_venv/bin/pip install --no-cache-dir dbt-core==1.12.8 dbt-snowflake==1.12.6

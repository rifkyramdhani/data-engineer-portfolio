"""Daily quick-commerce pipeline: check files, load one day, run dbt, reconcile."""
import json
import logging
import os
import sys
import urllib.request
from datetime import timedelta
from pathlib import Path

import pendulum
from airflow.exceptions import AirflowFailException
from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import Param, dag, get_current_context, task
from airflow.timetables.interval import CronDataIntervalTimetable
from cosmos import DbtTaskGroup, ExecutionConfig, ProfileConfig, ProjectConfig, RenderConfig

WIB = pendulum.timezone("Asia/Jakarta")
HOME = Path("/usr/local/airflow")
DATA = HOME / "data"
DBT_PROJECT = HOME / "warehouse" / "dbt"
DBT = HOME / "dbt_venv" / "bin" / "dbt"
sys.path.insert(0, str(HOME / "warehouse" / "scripts"))

TABLES = ["products", "orders", "order_items", "payments", "delivery_events"]


def alert(context):
    """Log every failed task, and send it to a webhook if one is configured."""
    ti = context["task_instance"]
    text = f"Pipeline failed: {ti.dag_id}.{ti.task_id}, run {ti.run_id}"
    logging.error(text)
    if url := os.environ.get("ALERT_WEBHOOK_URL"):
        request = urllib.request.Request(url, json.dumps({"text": text}).encode(),
                                         {"Content-Type": "application/json"})
        urllib.request.urlopen(request, timeout=10)


@dag(
    description=__doc__,
    schedule=CronDataIntervalTimetable("0 0 * * *", timezone=WIB),
    start_date=pendulum.datetime(2025, 10, 1, tz=WIB),
    catchup=False,
    max_active_runs=1,  # incremental models must not be merged by two runs at once
    max_active_tasks=5,
    params={"day": Param(None, type=["null", "string"], format="date",
                         description="Day to load. Leave empty to use the day of the run.")},
    default_args={"retries": 2, "retry_delay": timedelta(seconds=30), "on_failure_callback": alert},
    tags=["snowflake", "dbt", "quick-commerce"],
)
def quick_commerce_daily():
    @task
    def check_files():
        """Stop before anything is loaded if the day has not been delivered."""
        from load_snowflake import partition_files

        context = get_current_context()
        day = context["params"]["day"]
        if not day:
            start = context.get("data_interval_start")
            if start is None:
                raise AirflowFailException("Choose a day when triggering this DAG by hand")
            day = start.in_timezone(WIB).to_date_string()
        if not partition_files(DATA, "delivery_events", day):
            raise AirflowFailException(f"No files delivered for {day}")
        return day

    @task(map_index_template="{{ table }}")
    def load(table, day):
        """Replace this day's rows, so a retry or backfill never duplicates data."""
        from load_snowflake import replace_partition

        get_current_context()["table"] = table
        rows = replace_partition(DATA, table, day)
        print(f"{table} {day}: {rows} rows")
        return rows

    transform = DbtTaskGroup(
        group_id="dbt",
        project_config=ProjectConfig(DBT_PROJECT),
        profile_config=ProfileConfig(profile_name="quick_commerce", target_name="snowflake",
                                     profiles_yml_filepath=DBT_PROJECT / "profiles.yml"),
        execution_config=ExecutionConfig(dbt_executable_path=str(DBT)),
        render_config=RenderConfig(exclude=["tag:reconciliation"], should_detach_multiple_parents_tests=True),
    )

    reconcile = BashOperator(
        task_id="reconcile",
        bash_command=f"{DBT} test --project-dir {DBT_PROJECT} --profiles-dir {DBT_PROJECT} "
                     "--target snowflake --select tag:reconciliation",
        append_env=True,
        env={"DBT_TARGET_PATH": "/tmp/reconcile/target", "DBT_LOG_PATH": "/tmp/reconcile/logs"},
        retries=0,  # a wrong number stays wrong, so do not hide it behind retries
    )

    load.partial(day=check_files()).expand(table=TABLES) >> transform >> reconcile


quick_commerce_daily()

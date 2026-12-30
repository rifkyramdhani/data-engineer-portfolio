"""Upload generated files to the Snowflake stage, then run COPY INTO.

main() loads everything that is new. replace_partition() reloads one table for one day,
which is what the Airflow DAG uses for daily runs and backfills.
"""
import argparse
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import snowflake.connector

PROJECT = Path(__file__).resolve().parents[1]
DEFAULT_DATA = PROJECT.parents[1] / "data-generator" / "output"


def folders(data, through):
    """Yield (local file, stage folder). Partition folders after `through` are skipped."""
    for path in sorted((data / "raw").rglob("*")):
        if not path.is_file():
            continue
        parts = path.relative_to(data).parent.parts
        partition = parts[-1].split("=")[1] if "=" in parts[-1] else ""
        if through and partition > through:
            continue
        yield path, "/".join(parts if len(parts) > 1 else (*parts, path.stem))
    for path in sorted((data / "expected").glob("*.csv")):
        yield path, f"expected/{path.stem}"


# table: (partition column, file format, number of source columns)
PARTITIONED = {
    "products": ("snapshot_date", "csv_format", 4),
    "orders": ("load_date", "csv_format", 8),
    "order_items": ("load_date", "csv_format", 5),
    "payments": ("load_date", "json_format", 1),
    "delivery_events": ("ingest_date", "json_format", 1),
}


def connect():
    return snowflake.connector.connect(
        account=os.environ["SNOWFLAKE_ACCOUNT"], user=os.environ["SNOWFLAKE_USER"],
        private_key_file=os.environ["SNOWFLAKE_PRIVATE_KEY_PATH"],
        role="QC_LOADER", warehouse="QC_LOAD_WH", database="QUICK_COMMERCE", schema="RAW")


def partition_files(data, table, day):
    return sorted((Path(data) / "raw" / table / f"{PARTITIONED[table][0]}={day}").glob("*"))


def replace_partition(data, table, day):
    """Load one day of one table. Running it again gives the same rows, never duplicates."""
    column, file_format, width = PARTITIONED[table]
    files = partition_files(data, table, day)
    if not files:
        return 0
    folder = f"raw/{table}/{column}={day}"
    connection = connect()
    try:
        cursor = connection.cursor()
        for path in files:
            local = path.resolve().as_posix().replace("'", "\\'")
            cursor.execute(f"put 'file://{local}' '@landing/{folder}/' auto_compress=true overwrite=true")
        columns = ", ".join(f"${n}" for n in range(1, width + 1))
        # One transaction, so readers never see the day half loaded
        cursor.execute("begin")
        cursor.execute(f"delete from {table} where contains(_file_name, %s)", (f"{folder}/",))
        cursor.execute(f"""
            copy into {table} from (
              select {columns}, metadata$filename, metadata$start_scan_time from '@landing/{folder}/')
            file_format = (format_name = {file_format}) force = true""")
        rows = sum(row[3] for row in cursor.fetchall())
        cursor.execute("commit")
        return rows
    finally:
        connection.close()  # an open transaction is rolled back


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=DEFAULT_DATA)
    parser.add_argument("--through", help="only load partitions up to this date (YYYY-MM-DD)")
    args = parser.parse_args()
    data = args.data.resolve()
    if not (data / "manifest.json").exists():
        raise SystemExit(f"No generated data in {data}. Run data-generator/generate.py first.")

    connection = connect()
    try:
        def upload(item):
            path, folder = item
            local = path.as_posix().replace("'", "\\'")
            cursor = connection.cursor()
            cursor.execute(f"put 'file://{local}' '@landing/{folder}/' auto_compress=true overwrite=false")
            return cursor.fetchone()[6] == "UPLOADED"

        with ThreadPoolExecutor(max_workers=8) as pool:
            uploaded = sum(pool.map(upload, folders(data, args.through)))
        print(f"Uploaded {uploaded} new files")
        for result in connection.execute_string((PROJECT / "setup" / "03_copy_into.sql").read_text()):
            if result.description and result.description[0][0] == "file":
                rows = result.fetchall()
                print(f"{len(rows)} files, {sum(r[3] for r in rows)} rows: {rows[0][0]}")
    finally:
        connection.close()


if __name__ == "__main__":
    main()

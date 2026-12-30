"""Load generated files into DuckDB with the same raw tables as Snowflake, for tests without an account.

Each partition gets a load time of 01:00 on the following day, as a nightly load would,
so incremental models can be tested realistically. Run again with a later --through to add days.
"""
import argparse
from pathlib import Path

import duckdb

PROJECT = Path(__file__).resolve().parents[1]
DEFAULT_DATA = PROJECT.parents[1] / "data-generator" / "output"

CSV_TABLES = {
    "stores": "store_id varchar, store_name varchar, city varchar, area varchar",
    "customers": "customer_id varchar, customer_name varchar, email varchar, signup_date date",
    "products": "product_id varchar, product_name varchar, category varchar, price bigint",
    "orders": "order_id varchar, customer_id varchar, store_id varchar, ordered_at timestamptz, "
              "promised_minutes integer, subtotal bigint, discount bigint, delivery_fee bigint",
    "order_items": "order_id varchar, line_number integer, product_id varchar, quantity integer, unit_price bigint",
}
JSON_TABLES = ["payments", "delivery_events"]


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--data", type=Path, default=DEFAULT_DATA)
    parser.add_argument("--database", type=Path, default=PROJECT / "local.duckdb")
    parser.add_argument("--through", default="9999-12-31", help="only load partitions up to this date")
    args = parser.parse_args()
    raw, expected = args.data / "raw", args.data / "expected"
    if not (args.data / "manifest.json").exists():
        raise SystemExit(f"No generated data in {args.data}. Run data-generator/generate.py first.")

    con = duckdb.connect(str(args.database))
    con.execute("set timezone = 'Asia/Jakarta'")
    con.execute("create schema if not exists raw")
    con.execute("create table if not exists raw._loaded_files (file_name varchar primary key)")
    done = {row[0] for row in con.execute("select file_name from raw._loaded_files").fetchall()}

    for table in [*CSV_TABLES, *JSON_TABLES]:
        columns = CSV_TABLES.get(table, "payload json")
        con.execute(f"create table if not exists raw.{table} ({columns}, _file_name varchar, _loaded_at timestamptz)")
        single = raw / f"{table}.csv"
        for path in [single] if single.exists() else sorted((raw / table).glob("*/*")):
            name = path.relative_to(args.data).as_posix()
            partition = path.parent.name.split("=")[1] if "=" in path.parent.name else None
            if name in done or (partition and partition > args.through):
                continue
            loaded_at = f"timestamptz '{partition} 01:00:00+07' + interval 1 day" if partition else \
                "timestamptz '2000-01-01 00:00:00+07'"
            if table in CSV_TABLES:
                source = "read_csv(?, header = true, all_varchar = true, hive_partitioning = false)"
            else:
                source = "read_json_objects(?, format = 'newline_delimited', hive_partitioning = false)"
            con.execute(f"insert into raw.{table} select *, ?, {loaded_at} from {source}", [name, str(path)])
            con.execute("insert into raw._loaded_files values (?)", [name])
        print(f"raw.{table}: {con.execute(f'select count(*) from raw.{table}').fetchone()[0]} rows")

    for path in sorted(expected.glob("*.csv")):
        con.execute(f"create or replace table raw.expected_{path.stem} as select * from read_csv(?, header = true)",
                    [str(path)])
    con.close()


if __name__ == "__main__":
    main()

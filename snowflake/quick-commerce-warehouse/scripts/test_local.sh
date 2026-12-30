#!/usr/bin/env bash
# Full check without a Snowflake account: load most days, build, load the rest,
# build incrementally, then compare with the expected answers.
# Usage: scripts/test_local.sh <first load ends on, YYYY-MM-DD> [data folder]
set -euo pipefail
project="$(cd "$(dirname "$0")/.." && pwd)"
split="${1:?give the last date of the first load, for example 2025-12-28}"
data="${2:-$project/../../data-generator/output}"
export LOCAL_DUCKDB="$project/local.duckdb"
rm -f "$LOCAL_DUCKDB" "$LOCAL_DUCKDB.wal"

python "$project/scripts/load_local.py" --data "$data" --through "$split"
cd "$project/dbt"
export DBT_PROFILES_DIR=.
dbt build --target local --exclude tag:reconciliation
python "$project/scripts/load_local.py" --data "$data"
dbt build --target local

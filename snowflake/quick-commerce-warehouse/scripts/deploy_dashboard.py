"""Upload the dashboard and create it as a Streamlit app in Snowflake."""
import os
from pathlib import Path

import snowflake.connector

APP = Path(__file__).resolve().parents[1] / "dashboard"

connection = snowflake.connector.connect(
    account=os.environ["SNOWFLAKE_ACCOUNT"], user=os.environ["SNOWFLAKE_USER"],
    private_key_file=os.environ["SNOWFLAKE_PRIVATE_KEY_PATH"],
    role="QC_TRANSFORMER", warehouse="QC_TRANSFORM_WH", database="QUICK_COMMERCE", schema="OPS")
try:
    cursor = connection.cursor()
    cursor.execute("create stage if not exists dashboard_files")
    for name in ("streamlit_app.py", "environment.yml", "pages/ask_the_data.py"):
        local = (APP / name).as_posix().replace("'", "\\'")
        folder = name.rpartition("/")[0]
        cursor.execute(f"put 'file://{local}' '@dashboard_files/{folder}' auto_compress=false overwrite=true")
    cursor.execute("""
        create or replace streamlit store_operations
          from @quick_commerce.ops.dashboard_files
          main_file = 'streamlit_app.py'
          runtime_name = 'SYSTEM$WAREHOUSE_RUNTIME'
          query_warehouse = qc_analyst_wh
          title = 'Quick-commerce operations'""")
    cursor.execute("alter streamlit store_operations add live version from last")
    cursor.execute("grant usage on schema quick_commerce.ops to role qc_analyst")
    cursor.execute("grant usage on streamlit store_operations to role qc_analyst")
    print("Created. In Snowsight, open Projects > Streamlit > Quick-commerce operations.")
finally:
    connection.close()

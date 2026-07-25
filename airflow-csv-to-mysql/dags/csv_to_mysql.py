from datetime import datetime
from airflow import DAG
from airflow.operators.python import PythonOperator

import pandas as pd
from sqlalchemy import create_engine

CSV_PATH = "/opt/airflow/data/people.csv"
TABLE_NAME = "people"

MYSQL_CONN_STR = "mysql+pymysql://root:root@mysql:3306/testdb?charset=utf8mb4"

def load_csv_to_mysql():
    df = pd.read_csv(CSV_PATH)
    engine = create_engine(MYSQL_CONN_STR)
    df.to_sql(TABLE_NAME, con=engine, if_exists="replace", index=False)

with DAG(
    dag_id="csv_to_mysql",
    start_date=datetime(2025, 1, 1),
    schedule=None,
    catchup=False,
    tags=["demo"],
) as dag:
    load_task = PythonOperator(
        task_id="load_csv_to_mysql",
        python_callable=load_csv_to_mysql
    )
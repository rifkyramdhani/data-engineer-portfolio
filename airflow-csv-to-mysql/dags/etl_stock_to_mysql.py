from airflow import DAG
from airflow.providers.common.sql.operators.sql import SQLExecuteQueryOperator
from airflow.operators.python import PythonOperator
from airflow.hooks.base import BaseHook
from datetime import datetime
import pandas as pd
import mysql.connector

dag = DAG(
    'etl_stock_to_mysql',
    schedule=None,
    start_date=datetime(2024, 1, 1),
    catchup=False
)

# create table for database
create_table = SQLExecuteQueryOperator(
    task_id='create_table_mysql',
    conn_id='mysql-local',
    sql="""
    CREATE TABLE IF NOT EXISTS stock_data (
        id INT AUTO_INCREMENT PRIMARY KEY,
        date DATETIME,
        open_price DECIMAL(10,2),
        high_price DECIMAL(10,2),
        low_price DECIMAL(10,2),
        close_price DECIMAL(10,2),
        volume BIGINT
    );
    """,
    dag=dag,
)

# extract & transform
file_path = "/usr/local/airflow/dags/data/etl_stock_to_mysql/source/BTC-USD.csv"
transformed_directory = "/usr/local/airflow/dags/data/etl_stock_to_mysql/transformed/btc_transformed_data.csv"

def extract_transform():
    df = pd.read_csv(file_path)
    df['Date'] = pd.to_datetime(df['Date']).dt.tz_localize(None)
    df.to_csv(transformed_directory, index=False)

df_task = PythonOperator(
    task_id='extract_transform',
    python_callable=extract_transform,
    dag=dag,
)

# load
def load_to_mysql():
    connection = BaseHook.get_connection('mysql-local')
    db_conn = mysql.connector.connect(
        host=connection.host,
        user=connection.login,
        password=connection.password,
        database=connection.schema,
        port=connection.port
    )
    cursor = db_conn.cursor()
    df = pd.read_csv(transformed_directory)
    insert_query = """
    INSERT INTO stock_data (date, open_price, high_price, low_price, close_price, volume)
    VALUES (%s, %s, %s, %s, %s, %s);
    """
    for _, row in df.iterrows():
        cursor.execute(insert_query, (
            row['Date'], row['Open'], row['High'], row['Low'], row['Close'], row['Volume']
        ))
    db_conn.commit()
    cursor.close()
    db_conn.close()

load_task = PythonOperator(
    task_id='load_to_mysql',
    python_callable=load_to_mysql,
    dag=dag,
)

create_table >> df_task >> load_task
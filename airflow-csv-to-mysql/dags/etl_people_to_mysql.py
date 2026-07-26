from datetime import datetime
from airflow import DAG
from airflow.providers.common.sql.operators.sql import SQLExecuteQueryOperator
from airflow.operators.python import PythonOperator
from airflow.hooks.base import BaseHook
import pandas as pd
import mysql.connector

# Deklarasi DAG
dag = DAG(
    'etl_people_to_mysql',
    schedule=None,
    start_date=datetime(2024, 1, 1),
    catchup=False
)

# 1. CREATE TABLE: 
create_table = SQLExecuteQueryOperator(
    task_id='create_table_mysql',
    conn_id='mysql-local',
    sql="""
    CREATE TABLE IF NOT EXISTS people (
        id INT AUTO_INCREMENT PRIMARY KEY,
        first_name VARCHAR(255),
        last_name VARCHAR(255),
        age INT
    );
    """,
    dag=dag,
)

# 2. EXTRACT & TRANSFORM: Read and Clean
input_path = "/usr/local/airflow/dags/data/etl_people_to_mysql/source/people.csv"
output_path = "/usr/local/airflow/dags/data/etl_people_to_mysql/transformed/people_transformed.csv"

def extract_transform():
    
    
    df = pd.read_csv(input_path)
    
    # Cleaning and transform
    if 'name' in df.columns:
        df['name'] = df['name'].str.strip()
        
    df.to_csv(output_path, index=False)

df_task = PythonOperator(
    task_id='extract_transform',
    python_callable=extract_transform,
    dag=dag,
)

# 3. LOAD:
def load_to_mysql():
    # Get Airflow Admin UI Connection ('mysql-local')
    connection = BaseHook.get_connection('mysql-local')
    
    db_conn = mysql.connector.connect(
        host=connection.host,
        user=connection.login,
        password=connection.password,
        database=connection.schema,
        port=connection.port
    )
    cursor = db_conn.cursor()
    
    df = pd.read_csv(output_path)
    
    insert_query = """
    INSERT INTO people (first_name, last_name, age)
    VALUES (%s, %s, %s);
    """
    
    for _, row in df.iterrows():
        cursor.execute(insert_query, (
            row['first_name'], 
            row['last_name'], 
            row['age']
        ))
        
    db_conn.commit()
    cursor.close()
    db_conn.close()

load_task = PythonOperator(
    task_id='load_to_mysql',
    python_callable=load_to_mysql,
    dag=dag,
)

# ETL Flow
create_table >> df_task >> load_task
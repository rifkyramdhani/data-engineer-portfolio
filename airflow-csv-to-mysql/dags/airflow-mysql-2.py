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

# 1. CREATE TABLE: Menyiapkan struktur tabel 'people'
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

# 2. EXTRACT & TRANSFORM: Membaca people.csv dan melakukan pembersihan sederhana
def extract_transform():
    input_path = "/usr/local/airflow/dags/data/people.csv"
    output_path = "/usr/local/airflow/dags/data/people_transformed.csv"
    
    df = pd.read_csv(input_path)
    
    # Contoh pembersihan/transformasi data (opsional):
    # - Memastikan format string rapih
    if 'name' in df.columns:
        df['name'] = df['name'].str.strip()
        
    df.to_csv(output_path, index=False)

df_task = PythonOperator(
    task_id='extract_transform',
    python_callable=extract_transform,
    dag=dag,
)

# 3. LOAD: Mengambil data transformed_csv dan insert ke MySQL lokal
def load_to_mysql():
    # Ambil koneksi dari Airflow Admin UI ('mysql-local')
    connection = BaseHook.get_connection('mysql-local')
    
    db_conn = mysql.connector.connect(
        host=connection.host,
        user=connection.login,
        password=connection.password,
        database=connection.schema,
        port=connection.port
    )
    cursor = db_conn.cursor()
    
    df = pd.read_csv("/usr/local/airflow/dags/data/people_transformed.csv")
    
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

# Urutan Alur ETL
create_table >> df_task >> load_task
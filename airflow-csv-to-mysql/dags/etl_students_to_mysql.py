from airflow import DAG
from airflow.providers.common.sql.operators.sql import SQLExecuteQueryOperator
from airflow.operators.python import PythonOperator
from airflow.hooks.base import BaseHook
from datetime import datetime
import pandas as pd
import mysql.connector
import duckdb

dag = DAG(
    'etl_students_to_mysql',
    schedule=None,
    start_date=datetime(2024, 1, 1),
    catchup=False
)

# create table for truncate
prepare_table = SQLExecuteQueryOperator(
    task_id="prepare_mysql_table",
    conn_id="mysql-local",
    sql="""
    CREATE TABLE IF NOT EXISTS students (
        BinusianID INT PRIMARY KEY,
        Name VARCHAR(100),
        OfficialName VARCHAR(100),
        Address VARCHAR(255),
        CityAddress VARCHAR(50),
        PostalCode INT,
        Gender VARCHAR(10),
        Phone BIGINT,
        MaritalStatus VARCHAR(15),
        BirthDate DATE,
        BirthPlace VARCHAR(255),
        BirthCountry VARCHAR(3),
        Religion VARCHAR(15),
        Email VARCHAR(255),
        ComputerFlag INT,
        Citizenship VARCHAR(3),
        QueryDatetime DATETIME
    );
    TRUNCATE TABLE students;
    """,
    dag=dag,
)

file_path_gender = "/usr/local/airflow/dags/data/etl_students_to_mysql/source/Gender.csv"
file_path_maritalstatus = "/usr/local/airflow/dags/data/etl_students_to_mysql/source/MaritalStatus.csv"
file_path_person = "/usr/local/airflow/dags/data/etl_students_to_mysql/source/Person.csv"
file_path_religion = "/usr/local/airflow/dags/data/etl_students_to_mysql/source/Religion.csv"

file_path_gender_transformed = "/usr/local/airflow/dags/data/etl_students_to_mysql/transformed/Gender.csv"
file_path_maritalstatus_transformed = "/usr/local/airflow/dags/data/etl_students_to_mysql/transformed/MaritalStatus.csv"
file_path_person_transformed = "/usr/local/airflow/dags/data/etl_students_to_mysql/transformed/Person.csv"
file_path_religion_transformed = "/usr/local/airflow/dags/data/etl_students_to_mysql/transformed/Religion.csv"

fact_table_directory = "/usr/local/airflow/dags/data/etl_students_to_mysql/transformed/factstudents.csv"

# clean data

def clean_gender():
    df = pd.read_csv(file_path_gender)
    if 'Gender' in df.columns:
        df['Gender'] = df['Gender'].astype(str).str.strip().str.upper()
    df.to_csv(file_path_gender_transformed, index=False)

task_clean_gender = PythonOperator(
    task_id='clean_gender',
    python_callable=clean_gender,
    dag=dag,
)

def clean_marital():
    df = pd.read_csv(file_path_maritalstatus)
    if 'MaritalStatus' in df.columns:
        df['MaritalStatus'] = df['MaritalStatus'].astype(str).str.strip().str.upper()
    df.to_csv(file_path_maritalstatus_transformed, index=False)

task_clean_marital = PythonOperator(
    task_id='clean_marital',
    python_callable=clean_marital,
    dag=dag,
)

def clean_religion():
    df = pd.read_csv(file_path_religion)
    if 'Religion' in df.columns:
        df['Religion'] = df['Religion'].astype(str).str.strip().str.upper()
    df.to_csv(file_path_religion_transformed, index=False)

task_clean_religion = PythonOperator(
    task_id='clean_religion',
    python_callable=clean_religion,
    dag=dag,
)

def clean_person():
    df = pd.read_csv(file_path_person)
    target_columns = ['Gender','MaritalStatus','Religion']
    for col in target_columns:
        if col in df.columns:
            df[col] = df[col].astype(str).str.strip().str.upper()
    df['BirthDate'] = pd.to_datetime(df['BirthDate'], format="%d-%m-%y").dt.strftime("%Y-%m-%d")
    df.to_csv(file_path_person_transformed, index=False)

task_clean_person = PythonOperator(
    task_id='clean_person',
    python_callable=clean_person,
    dag=dag,
)

def join_tables():
    df_gender = pd.read_csv(file_path_gender_transformed)
    df_maritalstatus = pd.read_csv(file_path_maritalstatus_transformed)
    df_religion = pd.read_csv(file_path_religion_transformed)
    df_person = pd.read_csv(file_path_person_transformed)

    query = """
        SELECT 
            p.BinusianID,
            p.Name,
            p.OfficialName,
            p.Address,
            p.CityAddress,
            p.PostalCode,
            g.DescriptionLong AS Gender,
            p.Phone,
            m.DescriptionLong AS MaritalStatus,
            p.BirthDate,
            p.BirthPlace,
            p.BirthCountry,
            r.Description AS Religion,
            p.Email,
            p.ComputerFlag,
            p.Citizenship,
            NOW() AS QueryDatetime
        FROM df_person p 
        LEFT JOIN df_gender g ON p.Gender = g.Gender
        LEFT JOIN df_maritalstatus m ON p.MaritalStatus = m.MaritalStatus
        LEFT JOIN df_religion r ON p.Religion = r.Religion 
    """

    df_result = duckdb.sql(query).df()
    df_result.to_csv(fact_table_directory, index=False)

task_join_tables = PythonOperator(
    task_id='join_tables',
    python_callable=join_tables,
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
    df = pd.read_csv(fact_table_directory)
    insert_query = """
    INSERT INTO students (BinusianID, Name, OfficialName, Address, CityAddress, PostalCode, Gender, Phone, MaritalStatus, BirthDate, BirthPlace, BirthCountry, Religion, Email, ComputerFlag, Citizenship, QueryDatetime)
    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s);
    """
    for _, row in df.iterrows():
        cursor.execute(insert_query, (
            row['BinusianID'], row['Name'], row['OfficialName'], row['Address'], row['CityAddress'], row['PostalCode'], row['Gender'], row['Phone'], row['MaritalStatus'], row['BirthDate'], row['BirthPlace'], row['BirthCountry'], row['Religion'], row['Email'], row['ComputerFlag'], row['Citizenship'], row['QueryDatetime']
        ))
    db_conn.commit()
    cursor.close()
    db_conn.close()

load_task = PythonOperator(
    task_id='load_to_mysql',
    python_callable=load_to_mysql,
    dag=dag,
)

[
    task_clean_gender,
    task_clean_marital,
    task_clean_religion,
    task_clean_person
] >> task_join_tables >> prepare_table >> load_task

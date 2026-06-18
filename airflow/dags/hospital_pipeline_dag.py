from __future__ import annotations

from datetime import timedelta

from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.operators.bash import BashOperator
from airflow.utils.dates import days_ago

DUCKDB_PATH   = "/opt/airflow/data/hospital.duckdb"
DASHBOARD_OUT = "/opt/airflow/dashboard/index.html"
PDF_OUT       = "/opt/airflow/reports/hospital_report.pdf"
DBT_DIR       = "/opt/airflow/dbt_hospital"

default_args = {
    "owner": "data_engineer",
    "retries": 2,
    "retry_delay": timedelta(minutes=3),
    "email_on_failure": False,
}


def ingest(**ctx):
    import sys; sys.path.insert(0, "/opt/airflow")
    from ingestion.generate_data import run_ingestion
    counts = run_ingestion(db_path=DUCKDB_PATH)
    print(f"Generated: {counts}")
    ctx["ti"].xcom_push(key="counts", value=counts)


def validate(**ctx):
    import duckdb
    conn = duckdb.connect(DUCKDB_PATH)
    for table in ["raw.patients", "raw.admissions", "raw.diagnoses"]:
        count = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        if count == 0:
            raise ValueError(f"Table {table} is empty!")
        print(f"{table}: {count} rows OK")
    conn.close()


def gen_dashboard(**ctx):
    import sys; sys.path.insert(0, "/opt/airflow")
    from reporting.dashboard import run_dashboard
    run_dashboard(db_path=DUCKDB_PATH, output_path=DASHBOARD_OUT)


def gen_pdf(**ctx):
    import sys; sys.path.insert(0, "/opt/airflow")
    from reporting.pdf_report import run_pdf
    run_pdf(db_path=DUCKDB_PATH, output_path=PDF_OUT)


with DAG(
    dag_id="hospital_patient_pipeline",
    description="Generate synthetic patient data -> DuckDB -> dbt -> Dashboard + PDF + API",
    schedule_interval="@daily",
    start_date=days_ago(1),
    catchup=False,
    default_args=default_args,
    tags=["healthcare", "duckdb", "dbt", "etl"],
) as dag:

    t_ingest = PythonOperator(task_id="generate_and_ingest", python_callable=ingest)
    t_validate = PythonOperator(task_id="validate_raw_data", python_callable=validate)
    t_dbt_run = BashOperator(
        task_id="dbt_run",
        bash_command=f"cd {DBT_DIR} && dbt run --profiles-dir . --project-dir .",
    )
    t_dbt_test = BashOperator(
        task_id="dbt_test",
        bash_command=f"cd {DBT_DIR} && dbt test --profiles-dir . --project-dir .",
    )
    t_dashboard = PythonOperator(task_id="generate_dashboard", python_callable=gen_dashboard)
    t_pdf = PythonOperator(task_id="generate_pdf_report", python_callable=gen_pdf)

    t_ingest >> t_validate >> t_dbt_run >> t_dbt_test >> [t_dashboard, t_pdf]

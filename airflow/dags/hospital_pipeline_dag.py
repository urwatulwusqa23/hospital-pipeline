from __future__ import annotations

import time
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
    "retries": 1,
    "retry_delay": timedelta(minutes=2),
    "email_on_failure": False,
}


def _log_to_django(status: str, counts: dict, duration: float, error: str = "") -> None:
    try:
        import psycopg2
        conn = psycopg2.connect(
            host="postgres", dbname="airflow",
            user="airflow", password="airflow",
        )
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO analytics_pipelinerun
                (run_date, status, patient_count, admission_count,
                 diagnosis_count, duration_sec, error_message)
            VALUES (NOW(), %s, %s, %s, %s, %s, %s)
        """, (
            status,
            counts.get("patients", 0),
            counts.get("admissions", 0),
            counts.get("diagnoses", 0),
            round(duration, 2),
            error,
        ))
        conn.commit()
        cur.close()
        conn.close()
        print(f"[django-log] Logged {status} run to Django")
    except Exception as exc:
        print(f"[django-log] Could not write to Django DB: {exc}")


def ingest(**ctx):
    import sys
    sys.path.insert(0, "/opt/airflow")
    from ingestion.generate_data import run_ingestion
    t0 = time.time()
    counts = run_ingestion(db_path=DUCKDB_PATH)
    print(f"Ingested: {counts}")
    ctx["ti"].xcom_push(key="counts", value=counts)
    ctx["ti"].xcom_push(key="t0",     value=t0)


def validate(**ctx):
    import duckdb
    conn = duckdb.connect(DUCKDB_PATH)
    for table in ["raw.patients", "raw.admissions", "raw.diagnoses"]:
        n = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        if n == 0:
            raise ValueError(f"Table {table} is empty after ingestion!")
        print(f"{table}: {n} rows OK")
    conn.close()


def gen_dashboard(**ctx):
    import sys
    sys.path.insert(0, "/opt/airflow")
    from reporting.dashboard import run_dashboard
    run_dashboard(db_path=DUCKDB_PATH, output_path=DASHBOARD_OUT)


def gen_pdf(**ctx):
    import sys
    sys.path.insert(0, "/opt/airflow")
    from reporting.pdf_report import run_pdf
    run_pdf(db_path=DUCKDB_PATH, output_path=PDF_OUT)


def log_success(**ctx):
    ti     = ctx["ti"]
    counts = ti.xcom_pull(task_ids="generate_and_ingest", key="counts") or {}
    t0     = ti.xcom_pull(task_ids="generate_and_ingest", key="t0") or time.time()
    _log_to_django("success", counts, time.time() - t0)


def dag_failure_callback(context):
    _log_to_django(
        "failed", {}, 0,
        error=str(context.get("exception", "Unknown error")),
    )


with DAG(
    dag_id="hospital_patient_pipeline",
    description="Synthetic patient data -> DuckDB -> dbt -> Dashboard + PDF + API",
    schedule_interval="@daily",
    start_date=days_ago(1),
    catchup=False,
    default_args=default_args,
    on_failure_callback=dag_failure_callback,
    tags=["healthcare", "duckdb", "dbt", "etl"],
) as dag:

    t_ingest = PythonOperator(
        task_id="generate_and_ingest",
        python_callable=ingest,
    )
    t_validate = PythonOperator(
        task_id="validate_raw_data",
        python_callable=validate,
    )
    t_dbt_run = BashOperator(
        task_id="dbt_run",
        bash_command=(
            f"cd {DBT_DIR} && "
            "dbt run --profiles-dir . --project-dir ."
        ),
    )
    t_dbt_test = BashOperator(
        task_id="dbt_test",
        bash_command=(
            f"cd {DBT_DIR} && "
            "dbt test --profiles-dir . --project-dir ."
        ),
    )
    t_dashboard = PythonOperator(
        task_id="generate_dashboard",
        python_callable=gen_dashboard,
    )
    t_pdf = PythonOperator(
        task_id="generate_pdf_report",
        python_callable=gen_pdf,
    )
    t_log = PythonOperator(
        task_id="log_run_to_django",
        python_callable=log_success,
    )

    t_ingest >> t_validate >> t_dbt_run >> t_dbt_test >> [t_dashboard, t_pdf] >> t_log

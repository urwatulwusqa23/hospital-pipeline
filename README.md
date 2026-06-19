# Hospital Patient Data Pipeline

End-to-end healthcare data engineering pipeline using synthetic patient data.
Generates admissions, diagnoses, and outcomes — transforms with dbt — outputs
a dashboard, PDF report, and live REST API, with a Django admin panel for
pipeline monitoring.

---

## Architecture

```
Python (Faker)
     │  generates 500 patients · 1500 admissions · ~2000 diagnoses
     ▼
DuckDB  ──  raw.patients / raw.admissions / raw.diagnoses
     │
     ▼  (Airflow triggers dbt daily)
dbt-duckdb
     ├── staging.stg_patients
     ├── staging.stg_admissions
     ├── staging.stg_diagnoses
     ├── marts.patient_summary
     ├── marts.daily_admissions
     ├── marts.diagnosis_stats
     └── marts.outcome_analysis
     │
     ├──▶  dashboard/index.html       (Plotly — 6 interactive charts)
     ├──▶  reports/hospital_report.pdf (ReportLab — auto-generated PDF)
     ├──▶  http://localhost:8000       (FastAPI — REST analytics API)
     └──▶  http://localhost:8082       (Django — admin + pipeline monitor)
```

---

## Tech Stack

| Tool | Role |
|---|---|
| Python 3.11 + Faker | Synthetic patient data generation |
| DuckDB | Local analytical database (single file) |
| dbt-duckdb | 3-layer data modeling + quality tests |
| Apache Airflow | Daily orchestration — 7-task DAG |
| FastAPI + Uvicorn | High-performance analytics REST API |
| Django 4.2 | Admin panel + pipeline run monitoring |
| Plotly | Interactive HTML dashboard (6 charts) |
| ReportLab | Automated PDF report with KPI tables |
| Docker Compose | Full local environment, zero config |

---

## Services

| Service | Port | Credentials |
|---|---|---|
| Airflow webserver | 8081 | admin / admin |
| FastAPI (analytics API) | 8000 | — |
| Django admin | 8082 | admin / admin |
| PostgreSQL | 5432 | airflow / airflow |

---

## Quick Start

### 1. Clone and configure

```bash
git clone https://github.com/YOUR_USERNAME/hospital-pipeline.git
cd hospital-pipeline
cp .env.example .env
```

Generate a Fernet key and paste it into `.env`:

```bash
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

### 2. Start all services

```bash
docker compose up -d
```

First run takes 3–5 minutes while Docker pulls images and installs packages.
Watch the init container:

```bash
docker compose logs -f airflow-init
# wait for: "Admin user admin created"
```

### 3. Trigger the pipeline

1. Open [http://localhost:8081](http://localhost:8081) — login `admin / admin`
2. Find `hospital_patient_pipeline`
3. Toggle **ON** → click **Trigger DAG**
4. Watch 7 tasks turn green (~3–4 minutes)

### 4. View outputs

| Output | How to open |
|---|---|
| Interactive dashboard | `start dashboard\index.html` |
| PDF report | `start reports\hospital_report.pdf` |
| REST API docs | [http://localhost:8000/docs](http://localhost:8000/docs) |
| Django admin | [http://localhost:8082/admin](http://localhost:8082/admin) |
| Pipeline monitor | [http://localhost:8082](http://localhost:8082) |

---

## Data Model

```
raw layer (DuckDB)
  raw.patients      — 500 synthetic patients (Faker)
  raw.admissions    — 1500 hospital admissions
  raw.diagnoses     — ~2000 ICD-coded diagnoses

staging layer (dbt views)
  stg_patients      — cleaned, age calculated, age_group added
  stg_admissions    — length_of_stay computed, outcome ranked
  stg_diagnoses     — severity mapped to numeric score

marts layer (dbt tables)
  patient_summary   — one row per patient, admission + diagnosis totals
  daily_admissions  — admissions by day and ward
  diagnosis_stats   — ICD codes ranked by frequency + mortality rate
  outcome_analysis  — Recovered / Discharged / Deceased breakdown
```

---

## API Endpoints

Base URL: `http://localhost:8000`

```
GET /                       API index + endpoint list
GET /health                 DB connectivity check
GET /stats/summary          4 KPIs (patients, admissions, diagnoses, avg LOS)
GET /patients               Paginated patients — ?limit=50&offset=0&gender=Female
GET /admissions/daily       Daily counts — ?days=30
GET /admissions/by-ward     Per-ward totals and average length of stay
GET /diagnoses/top          Top N by case count — ?limit=10
GET /outcomes               Outcome breakdown with percentages
```

Full interactive docs at `/docs` (Swagger UI).

---

## Django Admin

The Django service at port 8082 provides:

- **Pipeline Run log** — every DAG run writes a record: timestamp, status,
  patient/admission/diagnosis counts, duration, and any error message
- **User management** — Django's built-in auth for admin access control
- **Dashboard view** — at `/` shows the last 10 runs with status badges

Login: [http://localhost:8082/admin](http://localhost:8082/admin) — `admin / admin`

---

## Airflow DAG

`hospital_patient_pipeline` — runs `@daily`, catchup disabled

```
generate_and_ingest
       │
validate_raw_data
       │
    dbt_run
       │
   dbt_test
       │
  ┌────┴────┐
generate_  generate_
dashboard  pdf_report
  └────┬────┘
       │
log_run_to_django
```

Retries: 2 × 3-minute delay. On failure, a record is written to Django automatically.

---

## Troubleshooting

**`dbt_run` fails with "table not found"**
The ingest task did not finish or errored. Check task logs in Airflow, then re-trigger.

**Dashboard or PDF is empty**
dbt has not run yet. Ensure `dbt_run` and `dbt_test` are green before the reporting tasks run.

**API returns 500**
The DuckDB file does not exist yet. Run the Airflow DAG first, then:
```bash
docker compose restart api
```

**Django admin shows no pipeline runs**
The `log_run_to_django` task writes only after a successful DAG run. Trigger the DAG and let it complete.

**Port conflict**
Change the host port in `docker-compose.yml` (left side of `HOST:CONTAINER`):
```yaml
ports:
  - "8083:8082"   # Django on 8083 instead
```

---

## Project Structure

```
hospital-pipeline/
├── .env                          Airflow + Postgres config (gitignored)
├── .env.example                  Template — copy and fill in
├── docker-compose.yml            5 services: postgres, airflow ×3, api, django
├── requirements.txt              All Python dependencies
├── ingestion/
│   └── generate_data.py          Faker-based synthetic data generator
├── reporting/
│   ├── dashboard.py              Plotly 6-chart HTML dashboard
│   └── pdf_report.py             ReportLab PDF with KPI tables
├── api/
│   └── main.py                   FastAPI REST API (7 endpoints)
├── django_app/
│   ├── manage.py
│   ├── hospital_admin/           Django project (settings, urls, wsgi)
│   └── analytics/                Django app — PipelineRun model + admin
├── airflow/dags/
│   └── hospital_pipeline_dag.py  7-task DAG with Django logging
└── dbt_hospital/
    ├── dbt_project.yml
    ├── profiles.yml
    ├── models/
    │   ├── staging/              3 views (patients, admissions, diagnoses)
    │   └── marts/                4 tables (summary, daily, stats, outcomes)
    └── tests/
        └── assert_valid_age.sql  Rejects patients with impossible ages
```

---

## Note on Data

All data is 100% synthetic, generated using the Faker library with a fixed
seed (`42`) for reproducibility. No real patient information was used at any
point. Safe for public GitHub.

from __future__ import annotations

import os
from typing import Any

import duckdb
import pandas as pd
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

DUCKDB_PATH = os.getenv("DUCKDB_PATH", "data/hospital.duckdb")

app = FastAPI(
    title="Hospital Patient Analytics API",
    description="REST API serving cleaned hospital data from DuckDB + dbt marts",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET"],
    allow_headers=["*"],
)


def query(sql: str) -> list[dict[str, Any]]:
    try:
        conn = duckdb.connect(DUCKDB_PATH, read_only=True)
        df = conn.execute(sql).df()
        conn.close()
        return df.to_dict(orient="records")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/")
def root():
    return {
        "name": "Hospital Patient Analytics API",
        "version": "1.0.0",
        "endpoints": [
            "/health",
            "/stats/summary",
            "/patients",
            "/admissions/daily",
            "/admissions/by-ward",
            "/diagnoses/top",
            "/outcomes",
        ]
    }


@app.get("/health")
def health():
    try:
        conn = duckdb.connect(DUCKDB_PATH, read_only=True)
        count = conn.execute("SELECT COUNT(*) FROM raw.patients").fetchone()[0]
        conn.close()
        return {"status": "healthy", "patient_count": count}
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Database error: {e}")


@app.get("/stats/summary")
def summary():
    return {
        "total_patients":   query("SELECT COUNT(*) AS n FROM raw.patients")[0]["n"],
        "total_admissions": query("SELECT COUNT(*) AS n FROM raw.admissions")[0]["n"],
        "total_diagnoses":  query("SELECT COUNT(*) AS n FROM raw.diagnoses")[0]["n"],
        "avg_length_of_stay": query("""
            SELECT ROUND(AVG(length_of_stay_days), 1) AS n
            FROM main_marts.patient_summary
            WHERE length_of_stay_days IS NOT NULL
        """)[0]["n"],
    }


@app.get("/patients")
def get_patients(
    limit: int = Query(default=50, le=500),
    offset: int = Query(default=0, ge=0),
    gender: str = Query(default=None),
):
    where = f"WHERE gender = '{gender}'" if gender else ""
    return query(f"""
        SELECT patient_id, gender, age_years, blood_type,
               city, country, total_admissions, total_diagnoses
        FROM main_marts.patient_summary
        {where}
        ORDER BY total_admissions DESC
        LIMIT {limit} OFFSET {offset}
    """)


@app.get("/admissions/daily")
def daily_admissions(days: int = Query(default=30, le=365)):
    return query(f"""
        SELECT admission_day, total_admissions, emergency_admissions,
               planned_admissions, avg_length_of_stay
        FROM main_marts.daily_admissions
        ORDER BY admission_day DESC
        LIMIT {days}
    """)


@app.get("/admissions/by-ward")
def admissions_by_ward():
    return query("""
        SELECT ward,
               SUM(total_admissions)             AS total_admissions,
               ROUND(AVG(avg_length_of_stay), 1) AS avg_los
        FROM main_marts.daily_admissions
        WHERE ward IS NOT NULL
        GROUP BY ward
        ORDER BY total_admissions DESC
    """)


@app.get("/diagnoses/top")
def top_diagnoses(limit: int = Query(default=10, le=50)):
    return query(f"""
        SELECT icd_code, diagnosis_name, department,
               total_cases, avg_severity_score
        FROM main_marts.diagnosis_stats
        ORDER BY total_cases DESC
        LIMIT {limit}
    """)


@app.get("/outcomes")
def outcomes():
    return query("""
        SELECT outcome, total_patients, pct_of_total
        FROM main_marts.outcome_analysis
        ORDER BY total_patients DESC
    """)

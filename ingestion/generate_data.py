from __future__ import annotations

import logging
import random
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any

import duckdb
from faker import Faker

logger = logging.getLogger(__name__)
fake = Faker()
Faker.seed(42)
random.seed(42)

WARDS = ["Cardiology", "Neurology", "Orthopedics", "Oncology",
         "Pediatrics", "Emergency", "ICU", "General"]

DIAGNOSES = [
    ("I21",  "Acute myocardial infarction",  "Cardiology"),
    ("I50",  "Heart failure",                "Cardiology"),
    ("I63",  "Cerebral infarction",          "Neurology"),
    ("G35",  "Multiple sclerosis",           "Neurology"),
    ("M16",  "Hip osteoarthritis",           "Orthopedics"),
    ("C34",  "Lung cancer",                  "Oncology"),
    ("C50",  "Breast cancer",                "Oncology"),
    ("J18",  "Pneumonia",                    "General"),
    ("E11",  "Type 2 diabetes",              "General"),
    ("N18",  "Chronic kidney disease",       "General"),
    ("S72",  "Fracture of femur",            "Orthopedics"),
    ("A41",  "Sepsis",                       "ICU"),
    ("J96",  "Respiratory failure",          "ICU"),
    ("R55",  "Syncope and collapse",         "Emergency"),
    ("K35",  "Acute appendicitis",           "Emergency"),
]

OUTCOMES = ["Recovered", "Discharged", "Transferred", "Deceased", "Still Admitted"]
OUTCOME_WEIGHTS = [0.55, 0.25, 0.10, 0.05, 0.05]

BLOOD_TYPES = ["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"]
GENDERS = ["Male", "Female", "Other"]
GENDER_WEIGHTS = [0.49, 0.49, 0.02]


@dataclass
class Patient:
    patient_id: str
    first_name: str
    last_name: str
    date_of_birth: str
    gender: str
    blood_type: str
    phone: str
    city: str
    country: str
    created_at: datetime


@dataclass
class Admission:
    admission_id: str
    patient_id: str
    ward: str
    admission_date: datetime
    discharge_date: datetime | None
    outcome: str
    attending_doctor: str
    bed_number: int
    emergency: bool
    notes: str


@dataclass
class Diagnosis:
    diagnosis_id: str
    admission_id: str
    patient_id: str
    icd_code: str
    diagnosis_name: str
    department: str
    diagnosed_at: datetime
    is_primary: bool
    severity: str


def generate_patients(n: int = 500) -> list[Patient]:
    patients = []
    for i in range(n):
        dob = fake.date_of_birth(minimum_age=1, maximum_age=95)
        patients.append(Patient(
            patient_id=f"PAT{i+1:05d}",
            first_name=fake.first_name(),
            last_name=fake.last_name(),
            date_of_birth=dob.isoformat(),
            gender=random.choices(GENDERS, weights=GENDER_WEIGHTS)[0],
            blood_type=random.choice(BLOOD_TYPES),
            phone=fake.phone_number()[:20],
            city=fake.city(),
            country=fake.country(),
            created_at=datetime.now(timezone.utc),
        ))
    logger.info("Generated %d patients", len(patients))
    return patients


def generate_admissions(
    patient_ids: list[str],
    n: int = 1500,
    days_back: int = 365,
) -> list[Admission]:
    admissions = []
    now = datetime.now(timezone.utc)

    for i in range(n):
        admission_date = now - timedelta(
            days=random.randint(0, days_back),
            hours=random.randint(0, 23),
        )
        los = random.randint(1, 30)
        outcome = random.choices(OUTCOMES, weights=OUTCOME_WEIGHTS)[0]
        discharge_date = (
            None if outcome == "Still Admitted"
            else admission_date + timedelta(days=los)
        )
        admissions.append(Admission(
            admission_id=f"ADM{i+1:06d}",
            patient_id=random.choice(patient_ids),
            ward=random.choice(WARDS),
            admission_date=admission_date,
            discharge_date=discharge_date,
            outcome=outcome,
            attending_doctor=f"Dr. {fake.last_name()}",
            bed_number=random.randint(1, 50),
            emergency=random.random() < 0.30,
            notes=fake.sentence(nb_words=10),
        ))

    logger.info("Generated %d admissions", len(admissions))
    return admissions


def generate_diagnoses(admissions: list[Admission]) -> list[Diagnosis]:
    diagnoses = []
    diag_counter = 1

    for adm in admissions:
        n_diagnoses = random.choices([1, 2, 3], weights=[0.6, 0.3, 0.1])[0]
        selected = random.sample(DIAGNOSES, k=min(n_diagnoses, len(DIAGNOSES)))

        for j, (icd, name, dept) in enumerate(selected):
            diagnoses.append(Diagnosis(
                diagnosis_id=f"DX{diag_counter:07d}",
                admission_id=adm.admission_id,
                patient_id=adm.patient_id,
                icd_code=icd,
                diagnosis_name=name,
                department=dept,
                diagnosed_at=adm.admission_date + timedelta(hours=random.randint(0, 6)),
                is_primary=(j == 0),
                severity=random.choice(["Mild", "Moderate", "Severe", "Critical"]),
            ))
            diag_counter += 1

    logger.info("Generated %d diagnoses", len(diagnoses))
    return diagnoses


def ensure_schema(conn: duckdb.DuckDBPyConnection) -> None:
    conn.execute("CREATE SCHEMA IF NOT EXISTS raw")
    conn.execute("CREATE SCHEMA IF NOT EXISTS staging")
    conn.execute("CREATE SCHEMA IF NOT EXISTS marts")

    conn.execute("""
        CREATE TABLE IF NOT EXISTS raw.patients (
            patient_id    VARCHAR PRIMARY KEY,
            first_name    VARCHAR,
            last_name     VARCHAR,
            date_of_birth VARCHAR,
            gender        VARCHAR,
            blood_type    VARCHAR,
            phone         VARCHAR,
            city          VARCHAR,
            country       VARCHAR,
            created_at    TIMESTAMPTZ
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS raw.admissions (
            admission_id      VARCHAR PRIMARY KEY,
            patient_id        VARCHAR NOT NULL,
            ward              VARCHAR,
            admission_date    TIMESTAMPTZ,
            discharge_date    TIMESTAMPTZ,
            outcome           VARCHAR,
            attending_doctor  VARCHAR,
            bed_number        INTEGER,
            emergency         BOOLEAN,
            notes             VARCHAR
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS raw.diagnoses (
            diagnosis_id    VARCHAR PRIMARY KEY,
            admission_id    VARCHAR NOT NULL,
            patient_id      VARCHAR NOT NULL,
            icd_code        VARCHAR,
            diagnosis_name  VARCHAR,
            department      VARCHAR,
            diagnosed_at    TIMESTAMPTZ,
            is_primary      BOOLEAN,
            severity        VARCHAR
        )
    """)


def load_all(db_path: str, n_patients: int = 500, n_admissions: int = 1500) -> dict:
    conn = duckdb.connect(db_path)
    ensure_schema(conn)

    conn.execute("DELETE FROM raw.diagnoses")
    conn.execute("DELETE FROM raw.admissions")
    conn.execute("DELETE FROM raw.patients")

    patients   = generate_patients(n_patients)
    admissions = generate_admissions(
        [p.patient_id for p in patients], n_admissions
    )
    diagnoses  = generate_diagnoses(admissions)

    conn.executemany("""
        INSERT OR REPLACE INTO raw.patients VALUES
        (?,?,?,?,?,?,?,?,?,?)
    """, [(p.patient_id, p.first_name, p.last_name, p.date_of_birth,
           p.gender, p.blood_type, p.phone, p.city, p.country, p.created_at)
          for p in patients])

    conn.executemany("""
        INSERT OR REPLACE INTO raw.admissions VALUES
        (?,?,?,?,?,?,?,?,?,?)
    """, [(a.admission_id, a.patient_id, a.ward, a.admission_date,
           a.discharge_date, a.outcome, a.attending_doctor,
           a.bed_number, a.emergency, a.notes)
          for a in admissions])

    conn.executemany("""
        INSERT OR REPLACE INTO raw.diagnoses VALUES
        (?,?,?,?,?,?,?,?,?)
    """, [(d.diagnosis_id, d.admission_id, d.patient_id, d.icd_code,
           d.diagnosis_name, d.department, d.diagnosed_at,
           d.is_primary, d.severity)
          for d in diagnoses])

    conn.close()

    counts = {
        "patients": len(patients),
        "admissions": len(admissions),
        "diagnoses": len(diagnoses),
    }
    logger.info("Loaded into DuckDB: %s", counts)
    return counts


def run_ingestion(db_path: str) -> dict:
    """Entry point called by Airflow."""
    return load_all(db_path)

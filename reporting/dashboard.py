from __future__ import annotations

import logging
from pathlib import Path

import duckdb
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

logger = logging.getLogger(__name__)

COLORS = ["#6366f1", "#f59e0b", "#10b981", "#ef4444",
          "#3b82f6", "#8b5cf6", "#ec4899", "#14b8a6"]


def load_data(db_path: str) -> dict[str, pd.DataFrame]:
    conn = duckdb.connect(db_path, read_only=True)
    data = {
        "daily":     conn.execute("SELECT * FROM main_marts.daily_admissions ORDER BY admission_day DESC").df(),
        "diagnosis": conn.execute("SELECT * FROM main_marts.diagnosis_stats ORDER BY total_cases DESC LIMIT 15").df(),
        "outcome":   conn.execute("SELECT * FROM main_marts.outcome_analysis").df(),
        "patients":  conn.execute("SELECT * FROM main_marts.patient_summary LIMIT 500").df(),
    }
    conn.close()
    return data


def build_dashboard(db_path: str, output_path: str) -> None:
    logger.info("Building dashboard from DuckDB...")
    d = load_data(db_path)

    daily = d["daily"].sort_values("admission_day")
    chart1 = go.Scatter(
        x=daily["admission_day"],
        y=daily["total_admissions"],
        mode="lines+markers",
        line=dict(color="#6366f1", width=2),
        fill="tozeroy",
        fillcolor="rgba(99,102,241,0.1)",
        name="Daily Admissions",
    )

    diag = d["diagnosis"].head(10)
    chart2 = go.Bar(
        x=diag["total_cases"],
        y=diag["diagnosis_name"],
        orientation="h",
        marker_color=COLORS[:len(diag)],
        name="Cases",
    )

    outcome = d["outcome"]
    chart3 = go.Pie(
        labels=outcome["outcome"],
        values=outcome["total_patients"],
        hole=0.4,
        marker_colors=COLORS,
        name="Outcomes",
    )

    ward_data = (
        d["daily"].groupby("ward")["total_admissions"]
        .sum().reset_index()
        .sort_values("total_admissions", ascending=False)
    ) if "ward" in d["daily"].columns else pd.DataFrame(
        {"ward": ["No data"], "total_admissions": [0]}
    )
    chart4 = go.Bar(
        x=ward_data["ward"],
        y=ward_data["total_admissions"],
        marker_color="#10b981",
        name="By Ward",
    )

    patients = d["patients"]
    if "age_years" in patients.columns:
        chart5 = go.Histogram(
            x=patients["age_years"],
            nbinsx=20,
            marker_color="#f59e0b",
            name="Age Distribution",
        )
    else:
        chart5 = go.Histogram(x=[0], name="No age data")

    if "emergency" in d["daily"].columns:
        emerg = d["daily"].groupby("emergency")["total_admissions"].sum().reset_index()
        emerg["label"] = emerg["emergency"].map({True: "Emergency", False: "Planned"})
        chart6 = go.Bar(
            x=emerg["label"],
            y=emerg["total_admissions"],
            marker_color=["#ef4444", "#6366f1"],
            name="Admission Type",
        )
    else:
        chart6 = go.Bar(x=["Emergency", "Planned"], y=[0, 0])

    fig = make_subplots(
        rows=3, cols=2,
        subplot_titles=(
            "Daily Admissions (Last 365 Days)",
            "Top 10 Diagnoses",
            "Patient Outcomes",
            "Admissions by Ward",
            "Patient Age Distribution",
            "Emergency vs Planned Admissions",
        ),
        specs=[
            [{"type": "scatter"}, {"type": "bar"}],
            [{"type": "pie"},     {"type": "bar"}],
            [{"type": "histogram"}, {"type": "bar"}],
        ],
        vertical_spacing=0.12,
        horizontal_spacing=0.10,
    )

    fig.add_trace(chart1, row=1, col=1)
    fig.add_trace(chart2, row=1, col=2)
    fig.add_trace(chart3, row=2, col=1)
    fig.add_trace(chart4, row=2, col=2)
    fig.add_trace(chart5, row=3, col=1)
    fig.add_trace(chart6, row=3, col=2)

    fig.update_layout(
        title=dict(
            text="Hospital Patient Analytics Dashboard",
            font=dict(size=26, color="#1e1b4b"),
            x=0.5,
        ),
        height=1500,
        showlegend=False,
        paper_bgcolor="#f8fafc",
        plot_bgcolor="#ffffff",
        font=dict(family="Inter, sans-serif", size=12),
    )

    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    fig.write_html(output_path, include_plotlyjs="cdn")
    logger.info("Dashboard saved -> %s", output_path)
    print(f"\nDashboard ready -> {output_path}\n")


def run_dashboard(db_path: str, output_path: str) -> None:
    build_dashboard(db_path, output_path)

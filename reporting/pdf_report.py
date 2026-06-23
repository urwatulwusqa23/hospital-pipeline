from __future__ import annotations

import logging
from datetime import datetime
from pathlib import Path

import duckdb
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
)

logger = logging.getLogger(__name__)

PURPLE = colors.HexColor("#6366f1")
DARK   = colors.HexColor("#1e1b4b")
LIGHT  = colors.HexColor("#f8fafc")
RED    = colors.HexColor("#ef4444")
GREEN  = colors.HexColor("#10b981")


def load_summary_data(db_path: str) -> dict:
    conn = duckdb.connect(db_path, read_only=True)
    data = {
        "total_patients":    conn.execute("SELECT COUNT(*) FROM raw.patients").fetchone()[0],
        "total_admissions":  conn.execute("SELECT COUNT(*) FROM raw.admissions").fetchone()[0],
        "total_diagnoses":   conn.execute("SELECT COUNT(*) FROM raw.diagnoses").fetchone()[0],
        "outcomes":          conn.execute("""
            SELECT outcome, total_patients, pct_of_total
            FROM main_marts.outcome_analysis
            ORDER BY total_patients DESC
        """).df(),
        "top_diagnoses":     conn.execute("""
            SELECT diagnosis_name, icd_code, total_cases, avg_severity_score
            FROM main_marts.diagnosis_stats
            ORDER BY total_cases DESC LIMIT 10
        """).df(),
        "ward_summary":      conn.execute("""
            SELECT ward, SUM(total_admissions) AS admissions
            FROM main_marts.daily_admissions
            GROUP BY ward
            ORDER BY admissions DESC
        """).df() if "ward" in [
            r[0] for r in conn.execute(
                "SELECT column_name FROM information_schema.columns WHERE table_name='daily_admissions'"
            ).fetchall()
        ] else pd.DataFrame({"ward": [], "admissions": []}),
        "avg_los":           conn.execute("""
            SELECT ROUND(AVG(length_of_stay_days), 1) AS avg_los
            FROM main_marts.patient_summary
            WHERE length_of_stay_days IS NOT NULL
        """).fetchone()[0],
        "mortality_rate":    conn.execute("""
            SELECT ROUND(pct_of_total, 1)
            FROM main_marts.outcome_analysis
            WHERE outcome = 'Deceased'
        """).fetchone(),
    }
    conn.close()
    return data


def build_pdf(db_path: str, output_path: str) -> None:
    logger.info("Generating PDF report...")
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)

    data = load_summary_data(db_path)
    doc  = SimpleDocTemplate(
        output_path,
        pagesize=A4,
        rightMargin=2*cm, leftMargin=2*cm,
        topMargin=2*cm,   bottomMargin=2*cm,
    )
    styles = getSampleStyleSheet()
    story  = []

    title_style = ParagraphStyle(
        "title", parent=styles["Title"],
        textColor=DARK, fontSize=24, spaceAfter=4,
    )
    subtitle_style = ParagraphStyle(
        "subtitle", parent=styles["Normal"],
        textColor=PURPLE, fontSize=12, spaceAfter=20,
    )
    heading_style = ParagraphStyle(
        "heading", parent=styles["Heading2"],
        textColor=DARK, fontSize=14, spaceBefore=16, spaceAfter=8,
    )

    story.append(Paragraph("Hospital Patient Analytics Report", title_style))
    story.append(Paragraph(
        f"Generated: {datetime.now().strftime('%B %d, %Y at %H:%M')}  |  "
        f"Data source: Synthetic patient dataset",
        subtitle_style,
    ))
    story.append(HRFlowable(width="100%", thickness=2, color=PURPLE))
    story.append(Spacer(1, 0.5*cm))

    story.append(Paragraph("Key Performance Indicators", heading_style))

    mortality = data["mortality_rate"]
    mortality_pct = f"{mortality[0]}%" if mortality else "N/A"
    avg_los = data["avg_los"] or "N/A"

    kpi_data = [
        ["Metric", "Value"],
        ["Total Patients",         f"{data['total_patients']:,}"],
        ["Total Admissions",       f"{data['total_admissions']:,}"],
        ["Total Diagnoses",        f"{data['total_diagnoses']:,}"],
        ["Average Length of Stay", f"{avg_los} days"],
        ["Mortality Rate",         mortality_pct],
    ]
    kpi_table = Table(kpi_data, colWidths=[10*cm, 6*cm])
    kpi_table.setStyle(TableStyle([
        ("BACKGROUND",     (0, 0), (-1, 0),  PURPLE),
        ("TEXTCOLOR",      (0, 0), (-1, 0),  colors.white),
        ("FONTNAME",       (0, 0), (-1, 0),  "Helvetica-Bold"),
        ("FONTSIZE",       (0, 0), (-1, 0),  11),
        ("ALIGN",          (0, 0), (-1, -1), "LEFT"),
        ("FONTNAME",       (0, 1), (-1, -1), "Helvetica"),
        ("FONTSIZE",       (0, 1), (-1, -1), 10),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [LIGHT, colors.white]),
        ("GRID",           (0, 0), (-1, -1), 0.5, colors.HexColor("#e2e8f0")),
        ("TOPPADDING",     (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING",  (0, 0), (-1, -1), 8),
        ("LEFTPADDING",    (0, 0), (-1, -1), 12),
    ]))
    story.append(kpi_table)
    story.append(Spacer(1, 0.5*cm))

    story.append(Paragraph("Patient Outcomes", heading_style))
    outcomes = data["outcomes"]
    if not outcomes.empty:
        out_rows = [["Outcome", "Patients", "% of Total"]]
        for _, row in outcomes.iterrows():
            out_rows.append([
                row["outcome"],
                f"{int(row['total_patients']):,}",
                f"{row['pct_of_total']:.1f}%",
            ])
        out_table = Table(out_rows, colWidths=[8*cm, 4*cm, 4*cm])
        out_table.setStyle(TableStyle([
            ("BACKGROUND",     (0, 0), (-1, 0),  PURPLE),
            ("TEXTCOLOR",      (0, 0), (-1, 0),  colors.white),
            ("FONTNAME",       (0, 0), (-1, 0),  "Helvetica-Bold"),
            ("FONTSIZE",       (0, 0), (-1, -1), 10),
            ("ALIGN",          (1, 0), (-1, -1), "CENTER"),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [LIGHT, colors.white]),
            ("GRID",           (0, 0), (-1, -1), 0.5, colors.HexColor("#e2e8f0")),
            ("TOPPADDING",     (0, 0), (-1, -1), 7),
            ("BOTTOMPADDING",  (0, 0), (-1, -1), 7),
            ("LEFTPADDING",    (0, 0), (-1, -1), 12),
        ]))
        story.append(out_table)

    story.append(Spacer(1, 0.5*cm))

    story.append(Paragraph("Top 10 Diagnoses", heading_style))
    diag = data["top_diagnoses"]
    if not diag.empty:
        diag_rows = [["ICD Code", "Diagnosis", "Cases", "Avg Severity"]]
        for _, row in diag.iterrows():
            diag_rows.append([
                row["icd_code"],
                row["diagnosis_name"][:40],
                f"{int(row['total_cases']):,}",
                f"{row['avg_severity_score']:.2f}",
            ])
        diag_table = Table(diag_rows, colWidths=[3*cm, 8*cm, 3*cm, 3*cm])
        diag_table.setStyle(TableStyle([
            ("BACKGROUND",     (0, 0), (-1, 0),  PURPLE),
            ("TEXTCOLOR",      (0, 0), (-1, 0),  colors.white),
            ("FONTNAME",       (0, 0), (-1, 0),  "Helvetica-Bold"),
            ("FONTSIZE",       (0, 0), (-1, -1), 9),
            ("ALIGN",          (2, 0), (-1, -1), "CENTER"),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [LIGHT, colors.white]),
            ("GRID",           (0, 0), (-1, -1), 0.5, colors.HexColor("#e2e8f0")),
            ("TOPPADDING",     (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING",  (0, 0), (-1, -1), 6),
            ("LEFTPADDING",    (0, 0), (-1, -1), 8),
        ]))
        story.append(diag_table)

    story.append(Spacer(1, 0.5*cm))
    story.append(HRFlowable(width="100%", thickness=1, color=PURPLE))
    story.append(Spacer(1, 0.2*cm))
    story.append(Paragraph(
        "CONFIDENTIAL — This report contains synthetic data generated for "
        "portfolio demonstration purposes only. No real patient data was used.",
        ParagraphStyle("footer", parent=styles["Normal"],
                       fontSize=8, textColor=colors.grey),
    ))

    doc.build(story)
    logger.info("PDF report saved -> %s", output_path)
    print(f"\nPDF report ready -> {output_path}\n")


def run_pdf(db_path: str, output_path: str) -> None:
    build_pdf(db_path, output_path)

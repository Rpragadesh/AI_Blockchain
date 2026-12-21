"""Audit report assembly and JSON / CSV / PDF export."""

from __future__ import annotations

import csv
import io
import json
import platform
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import sklearn

from .config import Settings, thresholds_from_settings
from .fingerprint import Fingerprint

REPORT_SCHEMA = "model-integrity-audit/1.0"


def new_audit_id() -> str:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S")
    return f"audit-{stamp}-{uuid.uuid4().hex[:6]}"


def build_report(
    settings: Settings,
    *,
    audit_id: str,
    baseline: Fingerprint,
    candidate: Fingerprint,
    candidate_entry: dict,
    comparison: dict,
    blockchain_result: dict,
    baseline_metadata: dict,
    reference_metadata: dict,
    assessment: dict,
) -> dict:
    created_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    report = {
        "report_schema": REPORT_SCHEMA,
        "audit_id": audit_id,
        "created_at": created_at,
        "model_id": settings.model_id,
        "model_display_name": settings.display_name,
        "candidate": {
            "candidate_id": candidate_entry["candidate_id"],
            "display_name": candidate_entry.get("display_name"),
            "kind": candidate_entry.get("kind"),
            "source": candidate_entry.get("source"),
            "description": candidate_entry.get("description"),
            "artifact_sha256": candidate_entry.get("sha256"),
            "fingerprint_hash": candidate.fingerprint_hash,
        },
        "baseline": {
            "artifact_sha256": baseline_metadata.get("artifact_sha256"),
            "algorithm": baseline_metadata.get("algorithm"),
            "trained_at": baseline_metadata.get("trained_at"),
            "fingerprint_hash": baseline.fingerprint_hash,
        },
        "reference_dataset": {
            "dataset_id": reference_metadata.get("dataset_id"),
            "sha256": reference_metadata.get("sha256"),
            "n_samples": reference_metadata.get("n_samples"),
            "random_state": reference_metadata.get("random_state"),
            "preprocessing_version": settings.preprocessing_version,
            "fingerprint_schema": settings.fingerprint_schema_version,
        },
        "fingerprint_comparison": comparison,
        "blockchain_verification": blockchain_result,
        "final_assessment": assessment,
        "thresholds": thresholds_from_settings(settings),
        "fingerprints": {
            "baseline": baseline.to_dict(),
            "candidate": candidate.to_dict(),
        },
        "system": {
            "python": platform.python_version(),
            "scikit_learn": sklearn.__version__,
            "numpy": np.__version__,
            "platform": platform.platform(),
        },
        "scope_and_limitations": [
            "The fingerprint covers predictions and probabilities on the fixed "
            "reference dataset only.",
            "Identical behavior on the reference inputs does not prove identical "
            "model weights or identical behavior on other inputs.",
            "A behavioral anomaly is not proof of malicious or unauthorized change.",
            "Blockchain anchoring verifies the integrity of a recorded hash; it does "
            "not detect model tampering by itself.",
            "The local Hardhat chain is a development environment, not a distributed "
            "production blockchain.",
            "The local SQLite audit history is supplementary and not independently "
            "tamper-proof.",
        ],
    }
    return report


def save_report(settings: Settings, report: dict) -> Path:
    settings.reports_dir.mkdir(parents=True, exist_ok=True)
    path = settings.reports_dir / f"{report['audit_id']}.json"
    report["report_path"] = _relative_to_project(settings, path)
    path.write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return path


def _relative_to_project(settings: Settings, path: Path) -> str:
    """Return a project-relative path when possible, otherwise an absolute one.

    The absolute fallback keeps reports usable when an operator configures a
    data directory outside the project tree (as the test suite does). It is a
    runtime value derived from configuration, never a hard-coded path.
    """
    resolved = path.resolve()
    try:
        return resolved.relative_to(settings.project_root).as_posix()
    except ValueError:
        return resolved.as_posix()


def export_json(report: dict) -> bytes:
    return (json.dumps(report, indent=2, sort_keys=True) + "\n").encode("utf-8")


def export_csv(report: dict) -> bytes:
    buffer = io.StringIO(newline="")
    writer = csv.writer(buffer, lineterminator="\r\n")
    comparison = report.get("fingerprint_comparison", {})
    agreement = comparison.get("agreement", {})
    divergence = comparison.get("probability_divergence", {})
    assessment = report.get("final_assessment", {})
    blockchain = report.get("blockchain_verification", {})

    writer.writerow(["Model Integrity Audit Report"])
    writer.writerow(["Audit ID", report.get("audit_id", "")])
    writer.writerow(["Created at", report.get("created_at", "")])
    writer.writerow(["Model ID", report.get("model_id", "")])
    writer.writerow(["Candidate", report.get("candidate", {}).get("display_name", "")])
    writer.writerow(["Candidate ID", report.get("candidate", {}).get("candidate_id", "")])
    writer.writerow(["Baseline fingerprint", report.get("baseline", {}).get("fingerprint_hash", "")])
    writer.writerow(["Candidate fingerprint", report.get("candidate", {}).get("fingerprint_hash", "")])
    writer.writerow(["Final assessment", assessment.get("assessment", "")])
    writer.writerow(["Blockchain status", blockchain.get("status", "")])
    writer.writerow(["Transaction hash", blockchain.get("transaction_hash", "")])
    writer.writerow([])
    writer.writerow(["Comparison Metric", "Value"])
    writer.writerow(["Prediction agreement (%)", agreement.get("agreement_percentage")])
    writer.writerow(["Prediction mismatches", agreement.get("n_mismatches")])
    writer.writerow(["Mean total-variation shift", divergence.get("mean_total_variation")])
    writer.writerow(["Max probability difference", divergence.get("max_absolute_difference")])
    writer.writerow(
        ["Mean Jensen-Shannon divergence (bits)", divergence.get("mean_jensen_shannon_bits")]
    )
    writer.writerow(["Anomaly count", comparison.get("anomaly_count")])
    writer.writerow([])
    writer.writerow(["Metric", "Baseline", "Candidate", "Delta"])
    for metric, values in comparison.get("metrics", {}).items():
        writer.writerow(
            [metric, values.get("baseline"), values.get("candidate"), values.get("delta")]
        )
    writer.writerow([])
    writer.writerow(["Detected anomaly", "Severity", "Value", "Threshold", "Message"])
    for anomaly in comparison.get("anomalies", []):
        writer.writerow(
            [
                anomaly.get("code"),
                anomaly.get("severity"),
                anomaly.get("value"),
                anomaly.get("threshold"),
                anomaly.get("message"),
            ]
        )
    writer.writerow([])
    writer.writerow(["Limitations"])
    for limitation in report.get("scope_and_limitations", []):
        writer.writerow([limitation])
    return buffer.getvalue().encode("utf-8-sig")


def export_pdf(report: dict) -> bytes:
    """Render a compact PDF without relying on a browser or external service."""
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.platypus import (
        ListFlowable,
        ListItem,
        Paragraph,
        SimpleDocTemplate,
        Spacer,
        Table,
        TableStyle,
    )

    buffer = io.BytesIO()
    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=16 * mm,
        rightMargin=16 * mm,
        topMargin=15 * mm,
        bottomMargin=15 * mm,
        title=f"Model Integrity Audit {report.get('audit_id', '')}",
    )
    styles = getSampleStyleSheet()
    small = ParagraphStyle(
        "Small", parent=styles["BodyText"], fontSize=8.5, leading=11
    )
    mono = ParagraphStyle(
        "Mono",
        parent=styles["BodyText"],
        fontName="Courier",
        fontSize=7.5,
        leading=10,
        wordWrap="CJK",
    )
    story = [
        Paragraph("AI Model Integrity Audit Report", styles["Title"]),
        Paragraph(
            "Blockchain-Anchored Behavioral Fingerprints", styles["Heading3"]
        ),
        Spacer(1, 5 * mm),
    ]

    comparison = report.get("fingerprint_comparison", {})
    agreement = comparison.get("agreement", {})
    divergence = comparison.get("probability_divergence", {})
    assessment = report.get("final_assessment", {})
    blockchain = report.get("blockchain_verification", {})
    candidate = report.get("candidate", {})
    baseline = report.get("baseline", {})

    summary_rows = [
        ["Audit ID", report.get("audit_id", "")],
        ["Created (UTC)", report.get("created_at", "")],
        ["Model ID", report.get("model_id", "")],
        ["Candidate", candidate.get("display_name", "")],
        ["Final assessment", assessment.get("assessment", "")],
        ["Prediction agreement", f"{agreement.get('agreement_percentage', 0)}%"],
        ["Mismatched samples", str(agreement.get("n_mismatches", ""))],
        ["Anomalies detected", str(comparison.get("anomaly_count", ""))],
        ["Blockchain status", blockchain.get("status", "")],
        ["Transaction", blockchain.get("transaction_hash") or "not available"],
    ]
    table = Table(summary_rows, colWidths=[42 * mm, 120 * mm])
    table.setStyle(
        TableStyle(
            [
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#cbd5e1")),
                ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#f1f5f9")),
                ("ROWBACKGROUNDS", (1, 0), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
                ("LEFTPADDING", (0, 0), (-1, -1), 4),
                ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                ("TOPPADDING", (0, 0), (-1, -1), 3),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
            ]
        )
    )
    story.extend([table, Spacer(1, 5 * mm)])

    story.append(Paragraph("Assessment", styles["Heading2"]))
    story.append(Paragraph(assessment.get("headline", ""), styles["BodyText"]))
    story.append(Paragraph(assessment.get("explanation", ""), small))
    story.append(Spacer(1, 3 * mm))

    story.append(Paragraph("Fingerprint hashes", styles["Heading2"]))
    story.append(
        Paragraph(
            f"Baseline SHA-256: {baseline.get('fingerprint_hash', '')}", mono
        )
    )
    story.append(
        Paragraph(
            f"Candidate SHA-256: {candidate.get('fingerprint_hash', '')}", mono
        )
    )
    story.append(
        Paragraph(
            f"Registered on-chain: {blockchain.get('registered_hash') or 'n/a'}", mono
        )
    )
    story.append(Spacer(1, 3 * mm))

    story.append(Paragraph("Behavioral comparison", styles["Heading2"]))
    metric_rows = [["Metric", "Baseline", "Candidate", "Delta"]]
    for metric, values in comparison.get("metrics", {}).items():
        metric_rows.append(
            [
                metric,
                str(values.get("baseline")),
                str(values.get("candidate")),
                str(values.get("delta")),
            ]
        )
    metric_table = Table(metric_rows, colWidths=[55 * mm, 36 * mm, 36 * mm, 35 * mm])
    metric_table.setStyle(
        TableStyle(
            [
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#cbd5e1")),
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e2e8f0")),
            ]
        )
    )
    story.extend([metric_table, Spacer(1, 3 * mm)])
    story.append(
        Paragraph(
            f"Mean total-variation probability shift: "
            f"{divergence.get('mean_total_variation')} | "
            f"Mean Jensen-Shannon divergence: "
            f"{divergence.get('mean_jensen_shannon_bits')} bits",
            small,
        )
    )
    story.append(Spacer(1, 3 * mm))

    story.append(Paragraph("Detected anomalies", styles["Heading2"]))
    anomaly_items = []
    for anomaly in comparison.get("anomalies", []):
        anomaly_items.append(
            ListItem(
                Paragraph(
                    f"<b>{anomaly.get('code')}</b> "
                    f"({anomaly.get('severity')}): {anomaly.get('message')}",
                    small,
                )
            )
        )
    if anomaly_items:
        story.append(ListFlowable(anomaly_items, bulletType="bullet", start="circle"))
    else:
        story.append(Paragraph("None.", small))
    story.append(Spacer(1, 3 * mm))

    story.append(Paragraph("Scope and limitations", styles["Heading2"]))
    limitation_items = [
        ListItem(Paragraph(text, small))
        for text in report.get("scope_and_limitations", [])
    ]
    story.append(
        ListFlowable(limitation_items, bulletType="bullet", start="circle")
    )
    story.append(Spacer(1, 3 * mm))
    story.append(
        Paragraph(
            "Generated by the AI-Based Framework for Detecting Unauthorized ML Model "
            "Changes Using Blockchain-Anchored Behavioral Fingerprints.",
            small,
        )
    )
    document.build(story)
    return buffer.getvalue()


def load_report_file(settings: Settings, audit_row: dict) -> dict | None:
    relative = audit_row.get("report_path")
    if not relative:
        return None
    path = (settings.project_root / relative).resolve()
    try:
        path.relative_to(settings.reports_dir.resolve())
    except ValueError:
        return None
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None

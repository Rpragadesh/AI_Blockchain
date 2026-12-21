"""Audit report assembly and export-format tests."""

from __future__ import annotations

import csv
import io
import json

from fingerprint_ai.reports import (
    REPORT_SCHEMA,
    export_csv,
    export_json,
    export_pdf,
    load_report_file,
)


def test_report_structure_and_limitations(clone_report) -> None:
    report = clone_report

    assert report["report_schema"] == REPORT_SCHEMA
    assert report["audit_id"].startswith("audit-")
    assert report["model_id"] == "iris-behavioral-classifier"
    assert report["candidate"]["candidate_id"] == "baseline-clone"
    assert report["baseline"]["fingerprint_hash"]
    assert report["candidate"]["fingerprint_hash"]
    assert report["reference_dataset"]["n_samples"] == 45
    assert report["fingerprint_comparison"]["comparable"] is True
    assert report["final_assessment"]["proof_of_attack"] is False
    assert len(report["scope_and_limitations"]) >= 5
    assert any(
        "fixed reference dataset" in item for item in report["scope_and_limitations"]
    )
    assert report["system"]["python"]
    assert report["thresholds"]["min_prediction_agreement"] == 95.0


def test_json_export_is_valid(clone_report) -> None:
    payload = export_json(clone_report)
    parsed = json.loads(payload.decode("utf-8"))
    assert parsed["audit_id"] == clone_report["audit_id"]


def test_csv_export_contains_summary_and_metrics(clone_report) -> None:
    payload = export_csv(clone_report)
    assert payload.startswith(b"\xef\xbb\xbf")  # UTF-8 BOM for spreadsheet tools

    rows = list(csv.reader(io.StringIO(payload.decode("utf-8-sig"))))
    flattened = ["|".join(row) for row in rows]
    text = "\n".join(flattened)

    assert "Model Integrity Audit Report" in text
    assert clone_report["audit_id"] in text
    assert "Prediction agreement (%)" in text
    assert "Mean Jensen-Shannon divergence (bits)" in text
    assert "Detected anomaly" in text
    assert "Limitations" in text


def test_pdf_export_is_a_pdf_document(clone_report) -> None:
    payload = export_pdf(clone_report)
    assert payload.startswith(b"%PDF-")
    assert payload.rstrip().endswith(b"%%EOF")
    assert len(payload) > 1000


def test_load_report_file_round_trip(shared_settings, clone_report) -> None:
    loaded = load_report_file(
        shared_settings, {"report_path": clone_report["report_path"]}
    )
    assert loaded is not None
    assert loaded["audit_id"] == clone_report["audit_id"]


def test_load_report_file_rejects_traversal_and_missing(shared_settings) -> None:
    assert load_report_file(shared_settings, {"report_path": None}) is None
    assert load_report_file(shared_settings, {"report_path": "../secret.json"}) is None
    assert load_report_file(shared_settings, {"report_path": "data/reports/none.json"}) is None


def test_report_path_is_saved_under_reports_dir(shared_settings, clone_report) -> None:
    from pathlib import Path

    path = Path(clone_report["report_path"])
    if not path.is_absolute():
        path = shared_settings.project_root / path
    assert path.exists()
    assert path.parent.resolve() == shared_settings.reports_dir.resolve()

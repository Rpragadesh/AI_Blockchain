"""Service orchestration: bootstrap, analysis, audit persistence, chain fallbacks."""

from __future__ import annotations

import json

import pytest

from fingerprint_ai import audit
from fingerprint_ai.fingerprint import load_fingerprint
from fingerprint_ai.services import (
    AnalysisError,
    BaselineIntegrityError,
    analyze_candidate,
    baseline_status,
    blockchain_overview,
    candidate_detail,
    dashboard_context,
    ensure_bootstrap,
    get_audit_report,
    independent_fingerprint_verification,
    load_trusted_baseline,
    register_baseline_on_chain,
)


def test_ensure_bootstrap_is_idempotent(shared_settings) -> None:
    first = baseline_status(shared_settings)
    second = ensure_bootstrap(shared_settings)
    assert first["ready"] is True
    assert second["ready"] is True
    assert second["fingerprint_hash"] == first["fingerprint_hash"]
    assert second["candidate_count"] == 7


def test_trusted_baseline_hashes_are_cross_checked(shared_settings) -> None:
    fingerprint, metadata = load_trusted_baseline(shared_settings)
    assert fingerprint.model_id == shared_settings.model_id
    assert fingerprint.artifact_sha256 == metadata["artifact_sha256"]
    assert (
        fingerprint.document["reference"]["sha256"]
        == metadata["reference_dataset"]["sha256"]
    )
    stored = load_fingerprint(shared_settings.baseline_fingerprint_file)
    assert stored.fingerprint_hash == fingerprint.fingerprint_hash


def test_baseline_status_never_raises_when_uninitialised(settings) -> None:
    settings.baseline_fingerprint_file.unlink()
    status = baseline_status(settings)
    assert status["ready"] is False
    assert status["error"]
    assert status["candidate_count"] >= 1


def test_modified_baseline_artifact_is_refused(settings) -> None:
    with settings.baseline_artifact.open("ab") as handle:
        handle.write(b"tampered")
    with pytest.raises(BaselineIntegrityError, match="artifact has changed"):
        load_trusted_baseline(settings)


def test_metadata_model_id_mismatch_is_refused(settings) -> None:
    metadata = json.loads(settings.baseline_metadata.read_text(encoding="utf-8"))
    metadata["model_id"] = "another-model"
    settings.baseline_metadata.write_text(json.dumps(metadata), encoding="utf-8")
    with pytest.raises(BaselineIntegrityError, match="model id"):
        load_trusted_baseline(settings)


def test_reference_dataset_mismatch_is_refused(settings) -> None:
    reference_meta = json.loads(settings.reference_meta.read_text(encoding="utf-8"))
    reference_meta["sha256"] = "0" * 64
    settings.reference_meta.write_text(json.dumps(reference_meta), encoding="utf-8")
    with pytest.raises(BaselineIntegrityError, match="reference dataset"):
        load_trusted_baseline(settings)


def test_analysis_of_identity_clone_offline(settings) -> None:
    report = analyze_candidate(settings, "baseline-clone", verify_on_chain=False)

    assert report["fingerprint_comparison"]["agreement"]["agreement_percentage"] == 100.0
    assert report["fingerprint_comparison"]["fingerprint_match"] is True
    assert (
        report["final_assessment"]["assessment"]
        == "no_significant_behavioral_difference"
    )
    assert report["final_assessment"]["proof_of_attack"] is False
    assert report["blockchain_verification"]["status"] == "not_requested"
    assert report["blockchain_verification"]["registration_transaction_hash"] is None

    report_path = settings.project_root / report["report_path"]
    assert report_path.exists()
    assert json.loads(report_path.read_text(encoding="utf-8"))["audit_id"] == (
        report["audit_id"]
    )

    stored = audit.get_audit(settings, report["audit_id"])
    assert stored is not None
    assert stored["candidate_id"] == "baseline-clone"
    assert stored["report"]["audit_id"] == report["audit_id"]


def test_analysis_with_unavailable_chain_degrades_gracefully(settings) -> None:
    report = analyze_candidate(settings, "baseline-clone", verify_on_chain=True)
    assert report["blockchain_verification"]["status"] == "unavailable"
    assert report["blockchain_verification"]["verified"] is False
    assert report["final_assessment"]["blockchain_verified"] is False


def test_tampered_label_shift_is_flagged(settings) -> None:
    report = analyze_candidate(settings, "tampered-label-shift", verify_on_chain=False)
    comparison = report["fingerprint_comparison"]
    codes = {anomaly["code"] for anomaly in comparison["anomalies"]}

    assert comparison["behavior_status"] == "suspicious_change"
    assert comparison["agreement"]["agreement_percentage"] < 95
    assert "prediction_disagreement" in codes
    assert report["final_assessment"]["behavioral_anomaly"] is True
    assert report["final_assessment"]["proof_of_attack"] is False


def test_unknown_candidate_raises_analysis_error(settings) -> None:
    with pytest.raises(AnalysisError, match="not registered"):
        analyze_candidate(settings, "missing-candidate", verify_on_chain=False)


def test_candidate_detail_and_fingerprint_persistence(settings) -> None:
    before = candidate_detail(settings, "baseline-clone")
    assert before["entry"]["candidate_id"] == "baseline-clone"

    analyze_candidate(settings, "baseline-clone", verify_on_chain=False)
    after = candidate_detail(settings, "baseline-clone")
    assert after["fingerprint"] is not None
    assert after["fingerprint"]["fingerprint_hash"]
    assert after["fingerprint"]["canonical_document"]["predictions"]


def test_audit_report_lookup(settings) -> None:
    report = analyze_candidate(settings, "baseline-clone", verify_on_chain=False)
    found = get_audit_report(settings, report["audit_id"])
    assert found is not None
    assert found["audit_id"] == report["audit_id"]
    assert get_audit_report(settings, "audit-does-not-exist") is None


def test_independent_hash_verification(shared_settings) -> None:
    fingerprint, _ = load_trusted_baseline(shared_settings)
    document = json.dumps(fingerprint.document)

    match = independent_fingerprint_verification(
        shared_settings, document, fingerprint.fingerprint_hash
    )
    assert match["match"] is True
    assert match["recomputed_hash"] == fingerprint.fingerprint_hash

    prefixed = independent_fingerprint_verification(
        shared_settings, document, "0x" + fingerprint.fingerprint_hash
    )
    assert prefixed["match"] is True

    mismatch = independent_fingerprint_verification(shared_settings, document, "0" * 64)
    assert mismatch["match"] is False

    with pytest.raises(ValueError, match="not valid JSON"):
        independent_fingerprint_verification(shared_settings, "{", "0" * 64)
    with pytest.raises(ValueError, match="JSON object"):
        independent_fingerprint_verification(shared_settings, "[]", "0" * 64)


def test_register_baseline_offline_fails_without_corrupting_metadata(settings) -> None:
    before = settings.baseline_metadata.read_text(encoding="utf-8")
    with pytest.raises(BaselineIntegrityError):
        register_baseline_on_chain(settings)
    assert settings.baseline_metadata.read_text(encoding="utf-8") == before


def test_blockchain_overview_offline(settings) -> None:
    overview = blockchain_overview(settings)
    assert overview["status"]["status"] == "unavailable"
    assert overview["record"] is None
    assert overview["write_key_configured"] is False
    assert overview["baseline_fingerprint_hash"]
    assert overview["anchor_matches_baseline"] is None
    assert overview["deployment"]["address"] is None


def test_dashboard_context_after_analysis(settings) -> None:
    report = analyze_candidate(settings, "baseline-clone", verify_on_chain=False)
    context = dashboard_context(settings)

    assert context["baseline"]["ready"] is True
    assert context["candidate_count"] == 7
    assert sum(1 for item in context["candidates"] if item["fingerprint"]) == 1
    assert context["audit_summary"]["total"] >= 1
    assert context["latest_audit"]["audit_id"] == report["audit_id"]
    assert context["latest_report"]["audit_id"] == report["audit_id"]
    assert context["blockchain"]["status"] == "unavailable"
    assert context["default_thresholds"]["min_prediction_agreement"] == 95.0

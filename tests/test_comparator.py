"""Threshold detection and verdict-combination tests."""

from __future__ import annotations

import numpy as np
import pytest

from fingerprint_ai.comparator import (
    ComparisonError,
    compare_fingerprints,
    compute_agreement,
    compute_probability_divergence,
    finalize_assessment,
)
from fingerprint_ai.fingerprint import Fingerprint, fingerprint_hash_from_document

THRESHOLDS = {
    "min_prediction_agreement": 95.0,
    "max_mean_probability_shift": 0.15,
    "max_max_probability_shift": 0.50,
    "max_accuracy_drop": 0.05,
}


def make_fingerprint(
    predictions,
    probabilities=None,
    *,
    accuracy: float = 0.90,
    model_id: str = "test-model",
    reference_sha: str = "reference-a",
    schema: str = "behavioral-fingerprint/1.0",
) -> Fingerprint:
    document = {
        "fingerprint_schema": schema,
        "model_id": model_id,
        "reference": {"sha256": reference_sha, "n_samples": len(predictions)},
        "class_labels": [0, 1, 2],
        "predictions": list(predictions),
        "probabilities": probabilities,
        "supports_probabilities": probabilities is not None,
        "probability_summary": {"available": probabilities is not None},
        "evaluation": {
            "accuracy": accuracy,
            "precision_macro": accuracy,
            "recall_macro": accuracy,
            "f1_macro": accuracy,
        },
    }
    return Fingerprint(
        model_id=model_id,
        artifact_sha256=None,
        document=document,
        fingerprint_hash=fingerprint_hash_from_document(document),
    )


def one_hot(n: int = 6):
    rows = []
    for index in range(n):
        row = [0.02, 0.02, 0.02]
        row[index % 3] = 0.96
        rows.append(row)
    return np.asarray(rows, dtype=float)


def test_compute_agreement_reports_mismatch_indices() -> None:
    result = compute_agreement([0, 1, 2, 0], [0, 1, 1, 2])
    assert result["n_samples"] == 4
    assert result["n_matches"] == 2
    assert result["n_mismatches"] == 2
    assert result["mismatch_indices"] == [2, 3]
    assert result["agreement_percentage"] == 50.0


def test_compute_agreement_rejects_bad_input() -> None:
    with pytest.raises(ComparisonError):
        compute_agreement([0], [0, 1])
    with pytest.raises(ComparisonError):
        compute_agreement([], [])


def test_probability_divergence_metrics() -> None:
    baseline = one_hot(3)
    identical = compute_probability_divergence(baseline, baseline.copy())
    assert identical["available"] is True
    assert identical["mean_total_variation"] == 0.0
    assert identical["mean_jensen_shannon_bits"] == 0.0
    assert identical["rows_with_probability_shift"] == 0

    uniform = np.full_like(baseline, 1 / 3)
    shifted = compute_probability_divergence(baseline, uniform)
    assert shifted["available"] is True
    assert shifted["mean_total_variation"] > 0.5
    assert shifted["max_absolute_difference"] > 0.5
    assert shifted["mean_jensen_shannon_bits"] > 0
    assert shifted["rows_with_probability_shift"] == 3


def test_probability_divergence_unavailable() -> None:
    result = compute_probability_divergence(None, np.zeros((2, 3)))
    assert result["available"] is False
    assert result["reason"]


def test_identical_fingerprints_have_no_behavioral_anomaly() -> None:
    probabilities = one_hot(6)
    baseline = make_fingerprint([0, 1, 2, 0, 1, 2], probabilities.tolist())
    candidate = make_fingerprint([0, 1, 2, 0, 1, 2], probabilities.tolist())

    comparison = compare_fingerprints(baseline, candidate, THRESHOLDS)

    assert comparison["comparable"] is True
    assert comparison["fingerprint_match"] is True
    assert comparison["agreement"]["agreement_percentage"] == 100.0
    assert comparison["anomaly_count"] == 0
    assert comparison["behavior_status"] == "no_significant_difference"
    assert comparison["max_severity"] == "info"
    assert any(
        anomaly["code"] == "fingerprint_match" for anomaly in comparison["anomalies"]
    )


def test_threshold_breaches_are_detected() -> None:
    baseline_probs = one_hot(6)
    candidate_probs = np.tile(np.array([1 / 3, 1 / 3, 1 / 3]), (6, 1))
    baseline = make_fingerprint([0, 1, 2, 0, 1, 2], baseline_probs.tolist(), accuracy=0.95)
    candidate = make_fingerprint(
        [1, 2, 0, 1, 2, 0], candidate_probs.tolist(), accuracy=0.50
    )

    comparison = compare_fingerprints(baseline, candidate, THRESHOLDS)
    codes = {anomaly["code"] for anomaly in comparison["anomalies"]}

    assert comparison["fingerprint_match"] is False
    assert comparison["agreement"]["agreement_percentage"] == 0.0
    assert {
        "prediction_disagreement",
        "mean_probability_shift",
        "max_probability_shift",
        "accuracy_drop",
        "fingerprint_mismatch",
    }.issubset(codes)
    assert comparison["anomaly_count"] >= 4
    assert comparison["behavior_status"] == "suspicious_change"
    assert comparison["max_severity"] == "high"
    assert comparison["largest_probability_shifts"]


def test_missing_probabilities_only_evaluates_labels() -> None:
    baseline = make_fingerprint([0, 1, 2, 0], None)
    candidate = make_fingerprint([0, 1, 2, 1], None)

    comparison = compare_fingerprints(baseline, candidate, THRESHOLDS)
    codes = {anomaly["code"] for anomaly in comparison["anomalies"]}
    assert comparison["probability_divergence"]["available"] is False
    assert "probability_output_unavailable" in codes
    # Agreement is 75%, so the label rule also fires.
    assert "prediction_disagreement" in codes


def test_different_reference_datasets_are_not_comparable() -> None:
    baseline = make_fingerprint([0, 1, 2], reference_sha="a")
    candidate = make_fingerprint([0, 1, 2], reference_sha="b")
    with pytest.raises(ComparisonError, match="different reference datasets"):
        compare_fingerprints(baseline, candidate, THRESHOLDS)


def test_different_model_ids_are_not_comparable() -> None:
    baseline = make_fingerprint([0, 1, 2], model_id="a")
    candidate = make_fingerprint([0, 1, 2], model_id="b")
    with pytest.raises(ComparisonError, match="logical model ids"):
        compare_fingerprints(baseline, candidate, THRESHOLDS)


def test_different_schemas_are_not_comparable() -> None:
    baseline = make_fingerprint([0, 1, 2], schema="behavioral-fingerprint/1.0")
    candidate = make_fingerprint([0, 1, 2], schema="behavioral-fingerprint/2.0")
    with pytest.raises(ComparisonError, match="schema versions"):
        compare_fingerprints(baseline, candidate, THRESHOLDS)


def _comparison(behavior_status: str) -> dict:
    return {"comparable": True, "behavior_status": behavior_status}


def test_finalize_verification_failure_takes_precedence() -> None:
    result = finalize_assessment(
        _comparison("suspicious_change"), {"status": "mismatch"}
    )
    assert result["assessment"] == "verification_failed"
    assert result["proof_of_attack"] is False
    assert result["blockchain_status"] == "mismatch"


def test_finalize_suspicious_behavior() -> None:
    result = finalize_assessment(
        _comparison("suspicious_change"), {"status": "unavailable"}
    )
    assert result["assessment"] == "suspicious_behavioral_change"
    assert result["behavioral_anomaly"] is True
    assert result["blockchain_verified"] is False
    assert result["proof_of_attack"] is False


def test_finalize_no_change_with_verified_anchor() -> None:
    result = finalize_assessment(
        _comparison("no_significant_difference"), {"status": "verified"}
    )
    assert result["assessment"] == "no_significant_behavioral_difference"
    assert result["blockchain_verified"] is True
    assert "matches the hash anchored on-chain" in result["explanation"]


def test_finalize_no_change_without_chain_makes_no_integrity_claim() -> None:
    for status in ("unavailable", "not_registered", "not_requested"):
        result = finalize_assessment(
            _comparison("no_significant_difference"), {"status": status}
        )
        assert result["assessment"] == "no_significant_behavioral_difference"
        assert result["blockchain_verified"] is False


def test_finalize_inconclusive() -> None:
    result = finalize_assessment(
        {"comparable": False, "behavior_status": "no_significant_difference"},
        {"status": "unavailable"},
    )
    assert result["assessment"] == "inconclusive"
    assert result["proof_of_attack"] is False

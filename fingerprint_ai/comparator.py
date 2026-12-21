"""Deterministic baseline-versus-candidate comparison and detection rules.

The detector is intentionally transparent and threshold based.  It reports
behavioral anomalies, not proof of an attack.  A behavioural difference can be
caused by legitimate retraining, a different algorithm, preprocessing drift,
or malicious tampering; the audit report states this distinction explicitly.
"""

from __future__ import annotations

import math
from typing import Any

import numpy as np

from .fingerprint import Fingerprint

METRIC_KEYS = ("accuracy", "precision_macro", "recall_macro", "f1_macro")
SEVERITY_ORDER = {"high": 3, "medium": 2, "low": 1, "info": 0}


class ComparisonError(RuntimeError):
    """Raised when two fingerprints cannot be compared meaningfully."""


def _js_divergence(p: np.ndarray, q: np.ndarray) -> float:
    p = np.clip(np.asarray(p, dtype=float), 1e-12, 1.0)
    q = np.clip(np.asarray(q, dtype=float), 1e-12, 1.0)
    m = 0.5 * (p + q)
    value = 0.5 * np.sum(p * np.log2(p / m) + q * np.log2(q / m))
    return float(max(0.0, value))


def compute_agreement(
    baseline_predictions: list[int], candidate_predictions: list[int]
) -> dict:
    if len(baseline_predictions) != len(candidate_predictions):
        raise ComparisonError("Prediction arrays have different lengths")
    if not baseline_predictions:
        raise ComparisonError("Cannot compare empty prediction arrays")
    baseline = np.asarray(baseline_predictions, dtype=int)
    candidate = np.asarray(candidate_predictions, dtype=int)
    matches = baseline == candidate
    mismatch_indices = np.flatnonzero(~matches).tolist()
    return {
        "n_samples": int(len(baseline)),
        "n_matches": int(np.sum(matches)),
        "n_mismatches": int(len(mismatch_indices)),
        "agreement_percentage": round(float(np.mean(matches) * 100.0), 4),
        "mismatch_indices": [int(index) for index in mismatch_indices],
    }


def compute_probability_divergence(
    baseline_probabilities: np.ndarray | None,
    candidate_probabilities: np.ndarray | None,
) -> dict:
    if baseline_probabilities is None or candidate_probabilities is None:
        return {
            "available": False,
            "reason": "One or both models do not expose probabilities.",
            "mean_absolute_difference": None,
            "max_absolute_difference": None,
            "mean_total_variation": None,
            "max_total_variation": None,
            "mean_jensen_shannon_bits": None,
            "mean_confidence_delta": None,
            "max_confidence_delta": None,
        }

    baseline = np.asarray(baseline_probabilities, dtype=float)
    candidate = np.asarray(candidate_probabilities, dtype=float)
    if baseline.shape != candidate.shape:
        raise ComparisonError("Probability matrices have different shapes")

    absolute_difference = np.abs(baseline - candidate)
    per_row_tv = 0.5 * np.sum(absolute_difference, axis=1)
    js_values = np.array(
        [_js_divergence(baseline[index], candidate[index]) for index in range(len(baseline))]
    )
    baseline_confidence = np.max(baseline, axis=1)
    candidate_confidence = np.max(candidate, axis=1)
    confidence_delta = candidate_confidence - baseline_confidence

    return {
        "available": True,
        "reason": None,
        "mean_absolute_difference": round(float(np.mean(absolute_difference)), 8),
        "max_absolute_difference": round(float(np.max(absolute_difference)), 8),
        "mean_total_variation": round(float(np.mean(per_row_tv)), 8),
        "max_total_variation": round(float(np.max(per_row_tv)), 8),
        "mean_jensen_shannon_bits": round(float(np.mean(js_values)), 8),
        "mean_confidence_delta": round(float(np.mean(confidence_delta)), 8),
        "max_confidence_delta": round(float(np.max(np.abs(confidence_delta))), 8),
        "rows_with_probability_shift": int(np.sum(per_row_tv > 1e-8)),
    }


def compare_fingerprints(
    baseline: Fingerprint,
    candidate: Fingerprint,
    thresholds: dict[str, float],
) -> dict:
    baseline_doc = baseline.document
    candidate_doc = candidate.document

    if baseline_doc["reference"]["sha256"] != candidate_doc["reference"]["sha256"]:
        raise ComparisonError(
            "Fingerprints were computed on different reference datasets and are not "
            "directly comparable."
        )
    if baseline_doc["fingerprint_schema"] != candidate_doc["fingerprint_schema"]:
        raise ComparisonError("Fingerprint schema versions differ")
    if baseline_doc["model_id"] != candidate_doc["model_id"]:
        raise ComparisonError("Fingerprints belong to different logical model ids")
    if len(baseline_doc["predictions"]) != len(candidate_doc["predictions"]):
        raise ComparisonError("Fingerprint prediction arrays have different lengths")

    agreement = compute_agreement(
        baseline_doc["predictions"], candidate_doc["predictions"]
    )
    divergence = compute_probability_divergence(
        baseline.probabilities, candidate.probabilities
    )

    baseline_metrics = baseline_doc["evaluation"]
    candidate_metrics = candidate_doc["evaluation"]
    metric_comparison: dict[str, Any] = {}
    for key in METRIC_KEYS:
        base_value = float(baseline_metrics.get(key, 0.0))
        cand_value = float(candidate_metrics.get(key, 0.0))
        metric_comparison[key] = {
            "baseline": round(base_value, 6),
            "candidate": round(cand_value, 6),
            "delta": round(cand_value - base_value, 6),
        }

    anomalies: list[dict[str, Any]] = []
    min_agreement = float(thresholds["min_prediction_agreement"])
    if agreement["agreement_percentage"] < min_agreement:
        anomalies.append(
            {
                "code": "prediction_disagreement",
                "severity": "high" if agreement["agreement_percentage"] < 90 else "medium",
                "message": (
                    f"Prediction agreement {agreement['agreement_percentage']:.2f}% is "
                    f"below the configured minimum of {min_agreement:.2f}%."
                ),
                "value": agreement["agreement_percentage"],
                "threshold": min_agreement,
                "affected_samples": agreement["n_mismatches"],
            }
        )

    if divergence["available"]:
        mean_tv = float(divergence["mean_total_variation"])
        max_mean_tv = float(thresholds["max_mean_probability_shift"])
        if mean_tv > max_mean_tv:
            anomalies.append(
                {
                    "code": "mean_probability_shift",
                    "severity": "medium" if mean_tv < 0.10 else "high",
                    "message": (
                        f"Mean total-variation probability shift {mean_tv:.4f} exceeds "
                        f"the configured maximum of {max_mean_tv:.4f}."
                    ),
                    "value": mean_tv,
                    "threshold": max_mean_tv,
                }
            )

        max_abs = float(divergence["max_absolute_difference"])
        max_allowed_abs = float(thresholds["max_max_probability_shift"])
        if max_abs > max_allowed_abs:
            anomalies.append(
                {
                    "code": "max_probability_shift",
                    "severity": "medium",
                    "message": (
                        f"Largest single probability difference {max_abs:.4f} exceeds "
                        f"the configured maximum of {max_allowed_abs:.4f}."
                    ),
                    "value": max_abs,
                    "threshold": max_allowed_abs,
                }
            )
    else:
        anomalies.append(
            {
                "code": "probability_output_unavailable",
                "severity": "low",
                "message": (
                    "Probability distributions were unavailable; only label agreement "
                    "was evaluated for this candidate."
                ),
                "value": None,
                "threshold": None,
            }
        )

    accuracy_delta = metric_comparison["accuracy"]["delta"]
    max_drop = float(thresholds["max_accuracy_drop"])
    if accuracy_delta < -max_drop:
        anomalies.append(
            {
                "code": "accuracy_drop",
                "severity": "medium",
                "message": (
                    f"Reference-set accuracy dropped by {abs(accuracy_delta):.4f}, "
                    f"exceeding the configured maximum drop of {max_drop:.4f}."
                ),
                "value": round(accuracy_delta, 6),
                "threshold": -max_drop,
            }
        )

    fingerprint_match = baseline.fingerprint_hash == candidate.fingerprint_hash
    anomalies.append(
        {
            "code": "fingerprint_mismatch" if not fingerprint_match else "fingerprint_match",
            "severity": "info",
            "message": (
                "The candidate's SHA-256 behavioural fingerprint differs from the "
                "baseline fingerprint. This records that behaviour changed; whether "
                "the change is significant is decided by the configured thresholds."
                if not fingerprint_match
                else "The candidate reproduces the baseline behavioural fingerprint exactly."
            ),
            "value": candidate.fingerprint_hash,
            "threshold": baseline.fingerprint_hash,
        }
    )

    rule_anomalies = [
        anomaly for anomaly in anomalies if anomaly["severity"] in {"high", "medium"}
    ]
    behavior_status = "suspicious_change" if rule_anomalies else "no_significant_difference"

    largest_shifts = []
    if divergence["available"] and candidate.probabilities is not None:
        candidate_probs = candidate.probabilities
        baseline_probs = baseline.probabilities
        per_sample_tv = 0.5 * np.sum(np.abs(baseline_probs - candidate_probs), axis=1)
        top_indices = np.argsort(per_sample_tv)[::-1][:5]
        for index in top_indices:
            if per_sample_tv[index] <= 0:
                continue
            largest_shifts.append(
                {
                    "reference_index": int(index),
                    "total_variation": round(float(per_sample_tv[index]), 8),
                    "baseline_probabilities": [
                        round(float(value), 8) for value in baseline_probs[index]
                    ],
                    "candidate_probabilities": [
                        round(float(value), 8) for value in candidate_probs[index]
                    ],
                    "baseline_prediction": int(baseline_doc["predictions"][index]),
                    "candidate_prediction": int(candidate_doc["predictions"][index]),
                }
            )

    max_severity = "info"
    for anomaly in anomalies:
        if SEVERITY_ORDER[anomaly["severity"]] > SEVERITY_ORDER[max_severity]:
            max_severity = anomaly["severity"]

    return {
        "comparable": True,
        "fingerprint_match": fingerprint_match,
        "baseline_fingerprint_hash": baseline.fingerprint_hash,
        "candidate_fingerprint_hash": candidate.fingerprint_hash,
        "agreement": agreement,
        "probability_divergence": divergence,
        "metrics": metric_comparison,
        "anomalies": anomalies,
        "anomaly_count": len(rule_anomalies),
        "max_severity": max_severity,
        "behavior_status": behavior_status,
        "largest_probability_shifts": largest_shifts,
        "thresholds": dict(thresholds),
        "interpretation": (
            "A behavioral anomaly is not proof of unauthorized modification. "
            "Review provenance, training records, and the on-chain fingerprint "
            "anchor before treating a difference as an incident."
        ),
    }


def finalize_assessment(comparison: dict, blockchain_result: dict) -> dict:
    """Combine behavioral evidence and blockchain verification into a verdict."""
    blockchain_status = blockchain_result.get("status", "unavailable")
    behavior_status = comparison["behavior_status"]

    if not comparison.get("comparable", False):
        assessment = "inconclusive"
        headline = "Analysis inconclusive"
        explanation = "The fingerprints could not be compared on equal terms."
    elif blockchain_status == "mismatch":
        assessment = "verification_failed"
        headline = "Fingerprint verification failed"
        explanation = (
            "The candidate does not match the trusted fingerprint registered on-chain. "
            "This proves the analyzed behavior differs from the anchored reference; it "
            "does not by itself prove who changed the model or why."
        )
    elif behavior_status == "suspicious_change":
        assessment = "suspicious_behavioral_change"
        headline = "Suspicious behavioral change detected"
        explanation = (
            "One or more configurable behavioral thresholds were exceeded. Review the "
            "candidate's provenance and the blockchain record before declaring an "
            "unauthorized modification."
        )
    else:
        assessment = "no_significant_behavioral_difference"
        headline = "No significant behavioral difference detected"
        if blockchain_status == "verified":
            explanation = (
                "The candidate agrees with the baseline within the configured thresholds "
                "and its fingerprint matches the hash anchored on-chain."
            )
        elif blockchain_status == "unavailable":
            explanation = (
                "The candidate agrees with the baseline within the configured thresholds, "
                "but blockchain verification was unavailable. Integrity anchoring is not "
                "claimed for this run."
            )
        elif blockchain_status == "not_registered":
            explanation = (
                "The candidate agrees with the baseline within the configured thresholds, "
                "but the baseline fingerprint has not been registered on-chain. Register "
                "the trusted baseline to enable verification."
            )
        else:
            explanation = (
                "The candidate agrees with the baseline within the configured thresholds. "
                "Blockchain verification was not completed successfully."
            )

    return {
        "assessment": assessment,
        "headline": headline,
        "explanation": explanation,
        "behavioral_anomaly": behavior_status == "suspicious_change",
        "blockchain_verified": blockchain_status == "verified",
        "blockchain_status": blockchain_status,
        "proof_of_attack": False,
        "disclaimer": (
            "This system detects behavioral differences on a fixed reference dataset "
            "and verifies fingerprint integrity against an on-chain record. It does not "
            "prove malicious intent, and behavior outside the reference inputs is not "
            "covered by the fingerprint."
        ),
    }
